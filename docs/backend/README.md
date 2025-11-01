# 🏄 SurForecast Backend - Documentação Completa

## 📋 Visão Geral

O **SurForecast Backend** é uma API FastAPI que fornece previsões de surf globais, orientação de praias e análise de condições oceanográficas. O sistema utiliza o **Supabase** como banco de dados principal e integra dados de múltiplas fontes externas (Stormglass API, Overpass API).

**Versão Atual**: 0.2.0  
**Python**: ≥ 3.11  
**Data da Documentação**: 1 de novembro de 2025

---

## 🏗️ Arquitetura Geral

```
┌─────────────────────────────────────────────────────────────┐
│                    SurForecast Backend                       │
│                                                               │
├─────────────────────────────────────────────────────────────┤
│                      FastAPI Server                          │
│  - Uvicorn (0.0.0.0:8000)                                   │
│  - CORS habilitado para frontend                            │
├─────────────────────────────────────────────────────────────┤
│                        API Routers                           │
│  ├── /api/forecast/point    (ForecastApi)                   │
│  └── /api/beach/resolve     (BeachOrientationApi)           │
├─────────────────────────────────────────────────────────────┤
│                   Camada de Serviços                         │
│  ├── ForecastService (Stormglass)                           │
│  ├── BeachOrientation (Overpass API)                        │
│  └── SupabaseClient (Supabase)                              │
├─────────────────────────────────────────────────────────────┤
│              Integrações Externas                            │
│  ├── Supabase (PostgreSQL + Auth)                           │
│  ├── Stormglass API (Dados Oceanográficos)                  │
│  └── Overpass API (Dados Geográficos)                       │
└─────────────────────────────────────────────────────────────┘
```

---

## 📂 Estrutura de Diretórios

```
backend/
├── app/
│   ├── main.py                    # Aplicação FastAPI principal
│   ├── config.py                  # Configurações e variáveis de ambiente
│   │
│   ├── api/
│   │   ├── forecastApi.py         # Endpoint: POST /api/forecast/point
│   │   └── beachOrientationApi.py # Endpoint: POST /api/beach/resolve
│   │
│   ├── services/
│   │   ├── forecastService.py     # Lógica de previsão (Stormglass)
│   │   ├── beachOrientationService.py  # Lógica de orientação (Overpass)
│   │   └── supabase_client.py     # Cliente Supabase
│   │
│   ├── schemas/
│   │   ├── forecastSchema.py      # Pydantic models: ForecastRequest/Response
│   │   └── beachOrientationSchema.py  # Pydantic models: OrientationRequest/Response
│   │
│   ├── models/
│   │   └── documentation.py       # Modelos de documentação (ativo)
│   │
│   └── tasks/
│       ├── __init__.py
│       └── cleanup_forecasts.py   # Tarefas agendadas (limpeza de cache)
│
├── tests/
│   ├── conftest.py                # Fixtures pytest
│   ├── test_forecast_service.py   # Testes ForecastService
│   ├── test_orientation_service.py # Testes BeachOrientation
│   └── test_supabase_mocking_examples.py # Exemplos mock Supabase
│
├── migrations/
│   ├── schema.sql                 # Schema inicial (referência)
│   └── versions/
│       └── 001_initial_schema.sql # Migrações SQL
│
├── pyproject.toml                 # Dependências do projeto
├── pytest.ini                     # Configuração pytest
├── .env.example                   # Exemplo de variáveis de ambiente
└── Dockerfile                     # Containerização
```

---

## 🔧 Configuração

### Variáveis de Ambiente

Copie `.env.example` para `.env` e preencha os valores obrigatórios:

```bash
cp .env.example .env
```

#### **Obrigatórias:**

| Variável | Descrição | Exemplo |
|----------|-----------|---------|
| `SUPABASE_URL` | URL do projeto Supabase | `https://xxxxx.supabase.co` |
| `SUPABASE_KEY` | Chave pública (anon key) | `eyJhbGc...` |
| `STORMGLASS_API_KEY` | Chave API Stormglass | `seu_token_aqui` |

#### **Opcionais:**

| Variável | Default | Descrição |
|----------|---------|-----------|
| `SUPABASE_SERVICE_ROLE_KEY` | - | Chave admin (operações sensíveis) |
| `STORMGLASS_TIMEOUT_SEC` | 10 | Timeout requisições Stormglass (segundos) |
| `OVERPASS_TIMEOUT_SEC` | 25 | Timeout requisições Overpass (segundos) |
| `FORECAST_RAW_CACHE_TTL_SEC` | 600 | TTL cache de dados brutos (segundos) |
| `LOG_LEVEL` | INFO | Nível de logging |
| `BEACH_SEARCH_RADII` | 100,300,1000,3000 | Raios busca costa (metros) |
| `FRONTEND_ORIGIN` | http://localhost:5173 | Origem CORS do frontend |

### Inicialização

```bash
# 1. Instalar dependências
pip install -e ".[dev]"

# 2. Validar configuração
python -c "from app.config import get_settings; print(get_settings())"

# 3. Iniciar servidor
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 4. Acessar documentação interativa
# http://localhost:8000/docs
```

---

## 📡 Endpoints da API

### 1️⃣ Health Check

```http
GET /health
```

**Resposta:**
```json
{
  "status": "ok"
}
```

---

### 2️⃣ Forecast (Previsão de Ondas)

```http
POST /api/forecast/point
Content-Type: application/json
```

**Request Body:**
```json
{
  "lat": 38.6,
  "lon": -9.2,
  "start": "2025-11-01T00:00:00Z",
  "end": "2025-11-03T00:00:00Z",
  "beach_facing_azimuth": 90.0
}
```

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-------------|-----------|
| `lat` | float | ✅ | Latitude em graus decimais |
| `lon` | float | ✅ | Longitude em graus decimais |
| `start` | ISO 8601 | ❌ | Início da previsão (padrão: agora) |
| `end` | ISO 8601 | ❌ | Fim da previsão (padrão: agora + 48h) |
| `beach_facing_azimuth` | float | ❌ | Azimute da praia em graus (0-360) |

**Response:**
```json
{
  "lat": 38.6,
  "lon": -9.2,
  "points": [
    {
      "time": "2025-11-01T00:00:00Z",
      "source": "stormglass",
      "waveHeight": 1.5,
      "wavePeriod": 8.5,
      "waveDirection": 270.0,
      "windSpeed": 12.3,
      "windDirection": 180.0,
      "waterTemperature": 17.5
    }
  ],
  "metadata": {
    "location": {"lat": 38.6, "lon": -9.2},
    "period": {
      "start": "2025-11-01T00:00:00Z",
      "end": "2025-11-03T00:00:00Z"
    },
    "generated_at": "2025-11-01T12:30:45Z",
    "beach_facing_azimuth": 90.0
  },
  "debug": null
}
```

**Códigos de Erro:**
- `400`: Parâmetros inválidos
- `502`: Erro Stormglass (rede ou autenticação)
- `500`: Erro interno do servidor

---

### 3️⃣ Beach Orientation (Orientação da Praia)

```http
POST /api/beach/resolve
Content-Type: application/json
```

**Request Body:**
```json
{
  "lat": 38.6,
  "lon": -9.2
}
```

**Response:**
```json
{
  "lat": 38.6,
  "lon": -9.2,
  "facing_azimuth": 90.0,
  "confidence": "high",
  "note": null,
  "debug": {
    "used_radius_m": 300,
    "tangent_bearing": 88.5,
    "water_sides": [true, false],
    "samples": [[38.6001, -9.2], [38.5999, -9.2]]
  }
}
```

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `facing_azimuth` | float \| null | Azimute virado para o oceano (0-360) |
| `confidence` | "low" \| "medium" \| "high" | Confiança do cálculo |
| `note` | string \| null | Motivo de falha (se houver) |
| `debug` | object | Info técnica para diagnóstico |

**Confiança:**
- **high**: Costa encontrada em raio ≤ 300m
- **medium**: Costa encontrada em raio maior
- **low**: Costa não encontrada ou ambiguidade

---

### 4️⃣ Chat Mock (Em Desenvolvimento)

```http
POST /api/chat/ask
Content-Type: application/json
```

**Nota:** Este endpoint é um placeholder e retorna resposta mock.

---

## 🔌 Integrações Externas

### Supabase (Banco de Dados)

**O que é:**  
PostgreSQL gerenciado na nuvem com autenticação integrada.

**Uso no Backend:**
- Armazenar previsões persistidas
- Gerenciar dados de praias
- Perfis de usuários e preferências
- Histórico de consultas

**Cliente:** `app/services/supabase_client.py`

**Tabelas Principais:**
- `beaches` - Informações das praias
- `forecasts` - Previsões armazenadas
- `users` - Dados de usuários
- `user_preferences` - Preferências por usuário

**Operações Suportadas:**
```python
from app.services.supabase_client import SupabaseClient

client = SupabaseClient()

# Buscar praias
beaches = await client.get_beaches()

# Buscar previsões
forecasts = await client.get_forecasts(beach_id=1)

# Inserir previsão
forecast = await client.insert_forecast({
    "beach_id": 1,
    "wave_height": 1.5,
    "forecast_time": "2025-11-01T00:00:00Z"
})
```

---

### Stormglass API (Dados Oceanográficos)

**O que é:**  
API com dados de previsão marinha (ondas, vento, temperatura).

**Uso no Backend:**  
Fetch de dados brutos de ondas, vento e temperatura da água.

**Service:** `app/services/forecastService.py`

**Parâmetros Disponíveis:**
```
waveHeight         - Altura da onda (metros)
wavePeriod         - Período da onda (segundos)
waveDirection      - Direção da onda (graus)
windSpeed          - Velocidade vento (m/s)
windDirection      - Direção vento (graus)
waterTemperature   - Temperatura água (°C)
```

**Fontes de Dados Preferidas:**
1. NOAA (National Oceanic and Atmospheric Administration)
2. Meteo
3. Stormglass

---

### Overpass API (Dados Geográficos)

**O que é:**  
API que consulta banco de dados OpenStreetMap para dados geográficos.

**Uso no Backend:**  
Determinar orientação de praias através de linhas de costa (coastline).

**Service:** `app/services/beachOrientationService.py`

**Queries Suportadas:**
1. **Coastline Query** - Busca linhas de costa próximas
2. **Water Detection** - Verifica se ponto está na água
3. **Tangent Calculation** - Calcula reta tangente à costa

---

## 🔐 Segurança

### Autenticação

- **Frontend → Backend**: CORS (validação de origem)
- **Backend → Supabase**: Token JWT da `SUPABASE_KEY`
- **Backend → APIs Externas**: Chaves de API (`STORMGLASS_API_KEY`, etc.)

### Variáveis Sensíveis

⚠️ **Nunca commitar `.env` ou credenciais no repositório!**

```bash
# Usar .env.example como referência
git add .env.example
git ignore .env
```

---

## 🧪 Testes

### Executar Testes

```bash
# Todos os testes
pytest

# Testes específicos
pytest tests/test_forecast_service.py -v

# Com cobertura
pytest --cov=app tests/
```

### Estrutura de Testes

```
tests/
├── conftest.py                      # Fixtures compartilhadas
├── test_forecast_service.py         # Testes ForecastService
├── test_orientation_service.py      # Testes BeachOrientation
└── test_supabase_mocking_examples.py # Exemplos mock
```

### Mock Supabase

Para testes sem conectar ao banco real:

```python
from app.services.supabase_client import SupabaseClient

# Modo mock
client = SupabaseClient(use_mock=True)
beaches = await client.get_beaches()  # Retorna dados fake
```

---

## 🐳 Docker & Docker Compose

### Build Local

```bash
# Build imagem
docker build -t surforecast-backend:latest .

# Executar container
docker run -p 8000:8000 \
  -e SUPABASE_URL="..." \
  -e SUPABASE_KEY="..." \
  -e STORMGLASS_API_KEY="..." \
  surforecast-backend:latest
```

### Docker Compose

```bash
# Iniciar todos os serviços
docker-compose up -d

# Logs backend
docker-compose logs -f backend

# Parar serviços
docker-compose down
```

### Dockerfile Features

✅ Multi-stage build  
✅ Venv isolado  
✅ Health check com curl  
✅ Layer caching otimizado  
✅ Python 3.11 slim base

---

## 📊 Camada de Serviços (Services)

### ForecastService

**Responsabilidade:** Orquestrar fetch de dados Stormglass, normalização e categorização.

**Fluxo:**
```
1. fetch_raw()      → Busca dados brutos Stormglass API
2. normalize()      → Converte em ForecastPoint
3. generate()       → Retorna ForecastResponse completa
```

**Exemplo de Uso:**
```python
from app.services.forecastService import ForecastService
from datetime import datetime, timezone, timedelta

service = ForecastService(
    lat=38.6,
    lon=-9.2,
    start=datetime.now(timezone.utc),
    end=datetime.now(timezone.utc) + timedelta(hours=48),
    beach_facing_azimuth=90.0
)

response = service.generate(include_debug=True)
print(f"Pontos: {len(response.points)}")
```

---

### BeachOrientation

**Responsabilidade:** Resolver orientação de praia através de queries ao Overpass API.

**Fluxo:**
```
1. _overpass_query_coastline()  → Busca linhas de costa
2. _closest_segment_point_and_tangent()  → Tangente mais próxima
3. _is_point_water()  → Detecta água vs terra
4. resolve()  → Retorna azimute e confiança
```

**Lógica de Detecção de Água:**
- Query Overpass por elementos próximos
- Análise de tags (water, waterway, natural=water, etc.)
- Suposição: oceano aberto = nenhum elemento próximo

**Exemplo de Uso:**
```python
from app.services.beachOrientationService import BeachOrientation

svc = BeachOrientation()
result = svc.resolve(lat=38.6, lon=-9.2)
print(f"Azimute: {result['facing_azimuth']}°")
print(f"Confiança: {result['confidence']}")
```

---

### SupabaseClient

**Responsabilidade:** Abstração CRUD para Supabase.

**Operações:**
- `get_beaches()` / `insert_beach()`
- `get_forecasts()` / `insert_forecast()`
- `get_user()` / `insert_user()`
- `get_user_preferences()` / `upsert_user_preferences()`
- `query_table()` - Genérico para qualquer tabela

**Modo Mock:**
```python
client = SupabaseClient(use_mock=True)
# Útil para testes sem conectar ao banco
```

---

## 📝 Schemas (Pydantic Models)

### forecastSchema.py

```python
class ForecastPoint(BaseModel):
    """Um ponto de previsão horária"""
    time: datetime
    source: Optional[str]
    waveHeight: Optional[float]
    wavePeriod: Optional[float]
    waveDirection: Optional[float]
    windSpeed: Optional[float]
    windDirection: Optional[float]
    waterTemperature: Optional[float]

class ForecastRequest(BaseModel):
    """Input para /api/forecast/point"""
    lat: float
    lon: float
    start: Optional[datetime] = None
    end: Optional[datetime] = None
    beach_facing_azimuth: Optional[float] = None

class ForecastResponse(BaseModel):
    """Output de /api/forecast/point"""
    lat: float
    lon: float
    points: List[ForecastPoint]
    metadata: Optional[Dict[str, Any]] = None
    debug: Optional[Dict[str, Any]] = None
```

### beachOrientationSchema.py

```python
class OrientationRequest(BaseModel):
    """Input para /api/beach/resolve"""
    lat: float
    lon: float

class OrientationResponse(BaseModel):
    """Output de /api/beach/resolve"""
    lat: float
    lon: float
    facing_azimuth: Optional[float]
    confidence: Literal["low", "medium", "high"]
    note: Optional[str]
    debug: Optional[Dict[str, Any]]
```

---

## ⚙️ Configuração (config.py)

**Padrão:** Singleton com `@lru_cache()`

```python
from app.config import get_settings

settings = get_settings()  # Retorna instância cacheada
print(settings.supabase_url)
print(settings.stormglass_timeout)
```

**Validações Implementadas:**
- Raios de busca positivos (beach_search_radii)
- Distâncias positivas (projection_distance, water_detection_radius)
- URLs obrigatórias
- Timeouts razoáveis

---

## 🚀 Inicialização (main.py)

**FastAPI Setup:**
- Middleware CORS com `FRONTEND_ORIGIN`
- Lifespan context manager (startup/shutdown)
- Routers inclusos: forecast + beach
- Health check em `/health`

**Lifespan Events:**
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting SurfForecast API...")
    yield
    # Shutdown
    logger.info("Shutting down SurfForecast API...")
```

---

## 📋 Dependências (pyproject.toml)

### Principais

```
fastapi==0.115.2          # Framework web
uvicorn[standard]==0.32.0 # Servidor ASGI
httpx==0.27.2             # Cliente HTTP
```

### Banco de Dados

```
supabase==2.4.2           # SDK Supabase
psycopg2-binary==2.9.9    # Driver PostgreSQL
gotrue==2.12.4            # Auth Supabase
```

### Dados & Geo

```
pydantic==2.9.2           # Validação
numpy==1.25.2             # Computação numérica
shapely==2.0.1            # Geometria (coastlines)
pyproj==3.6.0             # Projeções geográficas
```

### Dev (opcional)

```
pytest==8.3.3
pytest-asyncio==0.22.0
pytest-mock==3.12.0
```

---

## 🔄 Fluxo de Requisição Completo

### Exemplo: POST /api/forecast/point

```
1. Cliente HTTP envia request
   ↓
2. FastAPI valida contra ForecastRequest (Pydantic)
   ↓
3. forecast_point() em forecastApi.py é chamado
   ↓
4. ForecastService instanciado com parâmetros
   ↓
5. service.generate() orquestra:
   a. fetch_raw() → httpx request Stormglass
   b. normalize() → converte JSON em ForecastPoint[]
   c. Constrói ForecastResponse
   ↓
6. FastAPI serializa ForecastResponse em JSON
   ↓
7. Cliente recebe response com código 200
```

### Erros Esperados

- **400**: Lat/Lon fora do intervalo válido
- **502**: Stormglass indisponível (autenticação ou rede)
- **500**: Erro inesperado (log disponível em stderr)

---

## 🛠️ Desenvolvimento & Debugging

### Logging

```python
import logging
logger = logging.getLogger(__name__)

logger.info("Mensagem informativa")
logger.warning("Aviso")
logger.error("Erro capturado")
logger.exception("Erro com traceback")
```

**Nível configurável:** `LOG_LEVEL` env var (DEBUG, INFO, WARNING, ERROR)

### Modo Debug

```bash
# Iniciar com reload automático
uvicorn app.main:app --reload --log-level debug
```

### Exemplo de Teste Local

```bash
# Terminal 1: Iniciar backend
uvicorn app.main:app --reload

# Terminal 2: Fazer request
curl -X POST http://localhost:8000/api/forecast/point \
  -H "Content-Type: application/json" \
  -d '{
    "lat": 38.6,
    "lon": -9.2,
    "beach_facing_azimuth": 90.0
  }'
```

---

## 📈 Performance & Caching

### Cache Implementado

1. **Configuração (config.py)**
   - Cached com `@lru_cache()` - Singleton pattern
   - Evita re-parse de variáveis em cada request

2. **Dados Brutos (ForecastService)**
   - TTL: `FORECAST_RAW_CACHE_TTL_SEC` (padrão 600s)
   - Futuro: implementar Redis ou similar

### Otimizações

- Prefer Stormglass sources (NOAA > meteo > sg)
- Lazy evaluation em schemas Pydantic
- Reuse GEOD instance em BeachOrientation

---

## 🗺️ Roadmap & TODOs

### Em Progresso
- ✅ Integração Supabase
- ✅ API Forecast básica
- ✅ API Beach Orientation
- 🟡 Endpoint Chat (mock)

### Futuro
- Redis cache distribuído
- Rate limiting
- Autenticação JWT completa
- Webhook para notificações
- GraphQL opcional
- Métricas Prometheus

---

## 🤝 Contribuindo

Veja [Política de Contribuição de IA](.github/copilot-instructions.md).

**Resumo:**
1. Não editar main branch diretamente
2. Testar antes e depois de mudanças
3. Documentar reasoning de alterações
4. Submeter PR para review

---

## 📞 Suporte & Issues

**Problemas Comuns:**

| Erro | Causa | Solução |
|------|-------|---------|
| 403 Stormglass | API key inválida | Verificar `STORMGLASS_API_KEY` |
| CORS error | Frontend em origin não autorizada | Verificar `FRONTEND_ORIGIN` |
| Connection refused | Backend não rodando | `uvicorn app.main:app` |
| Timeout Overpass | API sobrecarregada | Aumentar `OVERPASS_TIMEOUT_SEC` |

---

## 📄 Licença

Parte do projeto SurForecast. Consulte LICENSE.md no raiz do repositório.

---

**Última Atualização:** 1 de novembro de 2025  
**Autor:** Backend Team  
**Status:** Em Desenvolvimento Ativo
