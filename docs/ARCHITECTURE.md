# Arquitetura Refatorada - ForecastService

## Fluxo de Inicialização e Geração

```
┌────────────────────────────────────────────────────────────────┐
│  ForecastService(lat, lon, start, end, beach_azimuth, ...)    │
│                                                                │
│  Armazena parâmetros de localização e temporal                │
│  Carrega configurações do Settings                            │
└────────────────┬─────────────────────────────────────────────┘
                 │
                 │ .generate(include_debug=False)
                 ▼
┌────────────────────────────────────────────────────────────────┐
│  ORQUESTRADOR: generate()                                      │
│                                                                │
│  Pipeline automático de 6 passos:                             │
│  1. fetch_raw() → Busca dados Stormglass                      │
│  2. normalize() → Converte em ForecastPoint                   │
│  3. categorize_conditions() → Aplica categorias               │
│  4. Build metadata → Informações da requisição                │
│  5. Optional debug → Análise de performance                   │
│  6. Create ForecastResponse → Objeto final                    │
└────────────────┬─────────────────────────────────────────────┘
                 │
                 ▼
         ForecastResponse
         ├─ lat: float
         ├─ lon: float
         ├─ points: List[ForecastPoint]
         │  ├─ time: datetime
         │  ├─ waveHeight, Period, Direction
         │  ├─ windSpeed, Direction
         │  ├─ swellHeightCategory
         │  ├─ swellPeriodCategory
         │  ├─ windSpeedCategory
         │  └─ angles: {wave_to_beach, wind_to_beach, etc}
         ├─ metadata: {location, period, generated_at, beach_azimuth}
         └─ debug: {raw_points_count, normalized, categorized, params}
```

## Estrutura de Classe

```
ForecastService
│
├─ Atributos de Instância
│  ├─ lat, lon: Coordenadas
│  ├─ start, end: Período temporal (UTC)
│  ├─ beach_facing_azimuth: Orientação da praia
│  ├─ params: Parâmetros Stormglass
│  ├─ timeout: HTTP timeout
│  ├─ settings: Configurações (carregadas no __init__)
│  ├─ stormglass_url: URL da API
│  └─ stormglass_key: Chave de autenticação
│
├─ Método Principal (Público)
│  └─ generate(include_debug) → ForecastResponse
│
├─ Métodos Intermediários (Públicos/Utilitários)
│  ├─ fetch_raw(lat, lon, start, end, params) → Dict
│  ├─ normalize(raw) → List[ForecastPoint]
│  ├─ categorize_conditions(point, beach_azimuth) → ForecastPoint
│  ├─ calculate_angles(wave_dir, wind_dir, beach_azimuth) → Dict
│  ├─ categorize_wave_height(height) → str
│  ├─ categorize_wave_period(period) → str
│  └─ categorize_wind_speed(speed) → str
│
└─ Métodos Auxiliares (Privados/Estáticos)
   ├─ _pick_source_value(val) → Optional[float]
   └─ _angle_diff(a, b) → float
```

## Padrões de Design Utilizados

### 1. **Builder Pattern** (implícito)
```python
service = ForecastService(...)  # "Building" a service instance
response = service.generate()   # "Building" a response
```

### 2. **Facade Pattern**
```python
# generate() esconde a complexidade do pipeline interno
# Usuário não precisa conhecer fetch_raw, normalize, etc.
response = service.generate()
```

### 3. **Dependency Injection** (Settings)
```python
# Settings carregados automaticamente no __init__
self.settings = get_settings()
```

### 4. **Composition over Inheritance**
```python
# ForecastService compõe com Settings, não herda
# Permite melhor testabilidade
```

## Fluxo de Dados

```
Stormglass API
    ↓ fetch_raw()
    ↓ (HTTP Request)
    ↓
Raw JSON
    ↓ normalize()
    ↓ (Converter para ForecastPoint)
    ↓
List[ForecastPoint] sem categorias
    ↓ categorize_conditions() [loop]
    ↓ (Aplicar labels + ângulos)
    ↓
List[ForecastPoint] categorizado
    ↓ + metadata + debug
    ↓
ForecastResponse
```

## Configurações Usadas (De config.py)

```python
Limites de Categorização:
├─ wave_height_very_small_max: 0.5m
├─ wave_height_small_max: 1.0m
├─ wave_height_medium_max: 2.0m
├─ wave_height_large_max: 3.5m
├─ wave_period_short_max: 8.0s
├─ wave_period_medium_max: 12.0s
├─ wind_speed_weak_max: 3.0m/s
├─ wind_speed_moderate_max: 8.0m/s
├─ wave_frontal_max: 30°
├─ wave_diagonal_max: 60°
├─ wave_lateral_max: 120°
├─ wind_onshore_max: 45°
├─ wind_side_onshore_max: 90°
└─ wind_side_offshore_max: 135°
```

## Integração com FastAPI

```
FastAPI Endpoint
    ↓ POST /api/forecast/point
    ↓ (recebe ForecastRequest)
    ↓
Inicializa ForecastService com req.lat, req.lon, ...
    ↓
Chama service.generate()
    ↓
Retorna ForecastResponse (serializada como JSON)
```

## Testabilidade

```
Fixture conftest.py:
    forecast_service → ForecastService(lat, lon, start, end, beach_azimuth)

Monkeypatch httpx.Client.get:
    → MockResponse(SAMPLE_STORMGLASS_RAW)

Testes podem:
    ✅ Testar generate() completo
    ✅ Testar métodos individuais
    ✅ Testar com dados vazios, erros, etc.
```

## Comparação de Performance

| Operação | Antes | Depois | Melhoria |
|----------|-------|--------|----------|
| Inicialização | O(1) vazio | O(1) com params | Defaults carregados |
| Geração forecast | 3-4 chamadas | 1 chamada (`generate()`) | -75% chamadas |
| Código de cliente | 8-10 linhas | 3-5 linhas | -50% LOC |
| Testabilidade | Média | Alta | Fixtures pré-configuradas |

## Segurança

- ✅ Validação de azimute: 0-360°
- ✅ Validação de coordenadas: Latitude, Longitude
- ✅ Timeout configurável
- ✅ Tratamento de exceções no `generate()`
- ✅ Logging de operações

## Próximos Passos Possíveis

1. **Caching**: Implementar cache TTL para raw_data
2. **Async/Await**: Versão assíncrona de `generate()`
3. **Validação**: Adicionar validators no `__init__`
4. **Hooks**: Métodos customizáveis antes/depois de cada etapa
5. **Streaming**: Retornar pontos via streaming para grandes períodos
