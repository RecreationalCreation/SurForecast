# Refatoração OOP - ForecastService

## Resumo da Refatoração

A classe `ForecastService` foi refatorada para seguir um design OOP mais limpo e intuitivo. Agora você **inicializa** a classe com os parâmetros de localização e período, e chama um **único método orquestrador** (`generate()`) para obter um objeto `ForecastResponse` completo.

## Mudanças Principais

### Antes (Design Anterior)
```python
# Criação sem parâmetros
service = ForecastService()

# Múltiplas chamadas sequenciais
raw = service.fetch_raw(lat, lon, start, end)
points = service.normalize(raw)
for p in points:
    service.categorize_conditions(p, beach_azimuth)

# Construção manual do response
response = ForecastResponse(
    lat=lat,
    lon=lon,
    points=points,
    metadata={...},
)
```

### Depois (Novo Design)
```python
# Inicialização com parâmetros
service = ForecastService(
    lat=40.5,
    lon=-8.7,
    start=datetime.now(timezone.utc),
    end=datetime.now(timezone.utc) + timedelta(hours=48),
    beach_facing_azimuth=90.0,
    timeout=20,
)

# Uma única chamada orquestrada
response = service.generate(include_debug=False)
```

## Parâmetros do `__init__`

```python
ForecastService(
    lat: float,                           # Latitude (obrigatório)
    lon: float,                           # Longitude (obrigatório)
    start: Optional[datetime] = None,     # Início (padrão: agora)
    end: Optional[datetime] = None,       # Fim (padrão: agora + 48h)
    beach_facing_azimuth: Optional[float] = None,  # Azimute da praia (0-360)
    params: str = "...",                  # Parâmetros Stormglass
    timeout: Optional[int] = None,        # Timeout HTTP (padrão: settings)
)
```

## Método `generate()`

O método orquestrador que executa o pipeline completo:

```python
response = service.generate(include_debug: bool = False) -> ForecastResponse
```

**Retorna um objeto `ForecastResponse` contendo:**
- `lat`, `lon`: Coordenadas
- `points`: Lista de `ForecastPoint` já categorizados
- `metadata`: Informações sobre a requisição (localização, período, azimute, etc.)
- `debug`: (opcional) Informações de debug

## Exemplo de Uso Completo

```python
from datetime import datetime, timezone, timedelta
from app.services.forecastService import ForecastService

# Criar serviço
service = ForecastService(
    lat=40.5,
    lon=-8.7,
    start=datetime(2025, 10, 28, 0, 0, 0, tzinfo=timezone.utc),
    end=datetime(2025, 10, 30, 0, 0, 0, tzinfo=timezone.utc),
    beach_facing_azimuth=180.0,
)

# Gerar forecast com debug
response = service.generate(include_debug=True)

# Acessar dados
print(f"Forecast para ({response.lat}, {response.lon})")
print(f"Total de pontos: {len(response.points)}")

for point in response.points:
    print(f"{point.time}: {point.swellHeightCategory} - {point.angles}")
```

## Integração na API FastAPI

```python
@router.post("/point", response_model=ForecastResponse)
async def forecast_point(req: ForecastRequest):
    service = ForecastService(
        lat=req.lat,
        lon=req.lon,
        start=req.start or datetime.now(timezone.utc),
        end=req.end or (datetime.now(timezone.utc) + timedelta(hours=48)),
        beach_facing_azimuth=req.beach_facing_azimuth,
    )
    
    return service.generate(include_debug=False)
```

## Benefícios da Refatoração

1. **Encapsulamento**: Os parâmetros são armazenados na instância, evitando passar argumentos repetidamente
2. **Clareza**: Um único método `generate()` deixa claro que é a entrada principal
3. **Testabilidade**: Fixtures podem criar instâncias pré-configuradas
4. **Flexibilidade**: Fácil adicionar novos parâmetros ao `__init__` sem quebrar código
5. **Defaults inteligentes**: `start` e `end` possuem defaults sensatos (agora..agora+48h)

## Métodos Públicos Mantidos

- `fetch_raw()`: Busca dados brutos (usado internamente por `generate()`)
- `normalize()`: Normaliza dados brutos em `ForecastPoint` objetos
- `categorize_conditions()`: Aplica categorização a um ponto
- `calculate_angles()`: Calcula ângulos entre swell/wind e praia
- `categorize_swell_height()`, `categorize_swell_period()`, etc.: Categorizações específicas

## Testes

Todos os 20 testes passam com sucesso:

```bash
cd backend
python -m pytest tests/test_forecast_service.py -v
```

Novos testes adicionados:
- `test_generate_complete_workflow`: Valida o novo pipeline `generate()`
- `test_generate_with_debug`: Valida saída de debug

## Migração

Se você tem código usando a interface antiga, simplesmente atualize para:

```python
# Antes
service = ForecastService()
raw = service.fetch_raw(lat, lon, start, end)
points = service.normalize(raw)
# ... mais código ...

# Depois
service = ForecastService(lat, lon, start, end)
response = service.generate()
# Pronto! response.points já contém tudo categorizado
```
