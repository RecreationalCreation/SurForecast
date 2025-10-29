# SurfForecast - Database & SQLAlchemy Setup ✅

## What Was Implemented

Este guia documenta a implementação **completa** de suporte a **FastAPI, SQLAlchemy async e Alembic** no projeto SurfForecast.

### ✅ Completed Tasks

#### 1. **Dependências adicionadas** (`backend/pyproject.toml`)
```
sqlalchemy==2.0.23       # ORM async-first
alembic==1.13.1         # Versionamento de BD
psycopg2-binary==2.9.9  # Driver PostgreSQL
asyncpg==0.30.0         # PostgreSQL async driver
aiosqlite==0.21.0       # SQLite async driver (desenvolvimento)
greenlet==3.0.2         # Corrotinas para SQLAlchemy
pytest-asyncio==0.22.0  # Testes async
```

#### 2. **Configuração de Banco** (`backend/app/database.py`)
- ✅ Engine async com suporte a SQLite e PostgreSQL
- ✅ Session factory com `AsyncSession`
- ✅ Lifespan events (startup/shutdown)
- ✅ Gerenciamento de pool de conexões
- ✅ Funções auxiliares (`init_db()`, `close_db()`, `create_all_tables()`)

#### 3. **Variáveis de Ambiente** (`backend/app/config.py`)
Adicionadas:
```python
database_url              # PostgreSQL ou SQLite
db_echo                   # Debug mode para SQL
db_pool_size              # Conexões base (padrão: 5)
db_max_overflow           # Conexões extras (padrão: 10)
db_pool_recycle          # Reciclagem (padrão: 3600s)
```

#### 4. **Modelos ORM** (`backend/app/models/`)
Criados com SQLAlchemy 2.0:

**User** - Usuário base
- `id` (PK), `email` (unique), `username` (unique), `password_hash`, `is_active`
- Relationship com `UserProfile` (1-to-1)

**UserProfile** - Preferências de surf
- `user_id` (FK), `surf_style`, `skill_level`
- `min_wave_height`, `max_wave_height`, `preferred_period`
- `wind_tolerance`, `max_wind_speed`, `preferred_wave_type`

**Beach** - Localização e orientação
- `id`, `name`, `country`, `region`, `latitude`, `longitude`
- `beach_facing_azimuth` (azimute calculado pela BeachOrientationService)
- Unique constraint em (latitude, longitude)
- Relationship com `Forecast` (1-to-many)

**Forecast** - Dados persistidos de previsão
- `beach_id` (FK), `forecast_time`, `wave_height`, `wave_period`, `wave_direction`
- `wind_speed`, `wind_direction`, `water_temperature`, `swell_height`
- **Categorização**: `wave_height_category`, `wave_period_category`, etc.
- **Pontuação**: `base_score`, `personalization_factor`, `final_score`
- Timestamps: `created_at`, `updated_at`

#### 5. **Repositórios (DAOs)** (`backend/app/repositories/`)

**UserRepository**
- `get_by_email(email: str)`
- `get_by_username(username: str)`
- `email_exists()`, `username_exists()`

**BeachRepository**
- `get_by_coordinates(lat, lon)`
- `get_by_country(country)`, `get_by_region(region)`
- `search_by_name(name)` (case-insensitive LIKE)

**ForecastRepository**
- `get_latest_by_beach(beach_id)`
- `get_by_time_range(beach_id, start, end)`
- `get_best_conditions(beach_id)` - Ordenado por score
- `get_by_score_range(beach_id, min_score, max_score)`

#### 6. **Alembic Setup** (`backend/migrations/`)
- ✅ Configuração automática para usar `get_settings()`
- ✅ Suporte a async com `async_sessionmaker`
- ✅ Primeira migração gerada: `41b81d64b016_initial_schema`

Comandos úteis:
```bash
alembic revision --autogenerate -m "Descrição"  # Criar migração
alembic upgrade head                             # Aplicar
alembic downgrade -1                             # Reverter
alembic history                                  # Ver histórico
```

#### 7. **Integração FastAPI** (`backend/app/main.py`)
- ✅ Lifespan context manager para startup/shutdown
- ✅ `init_db()` chamado automaticamente
- ✅ Pool de conexões gerenciado pelo FastAPI

#### 8. **Testes de Integração** (`backend/tests/test_database_integration.py`)
7 testes implementados:
- ✅ `test_user_creation` - Criar usuário
- ✅ `test_user_get_by_email` - Buscar por email
- ✅ `test_user_profile_relationship` - Relacionamento 1-to-1
- ✅ `test_beach_creation` - Criar praia
- ✅ `test_beach_get_by_coordinates` - Buscar por coords
- ✅ `test_beach_search_by_name` - Busca textual
- ✅ `test_beach_get_by_country` - Filtrar por país

**Resultado**: 7/7 ✅ PASSING

#### 9. **Seeding de Dados** (`backend/scripts/seed_data.py`)
Script para popular BD com dados de exemplo:
```bash
python -m scripts.seed_data
```

Cria:
- 4 praias (Portugal + USA)
- 28 previsões (7 dias × 4 praias)

#### 10. **Documentação**
- ✅ `docs/DATABASE_SETUP.md` - Guia completo de BD
- ✅ `docs/QUICK_START.md` - Setup rápido
- ✅ `.env.example` - Todas as variáveis documentadas

#### 11. **Docker Compose**
- ✅ PostgreSQL 15 Alpine
- ✅ Healthchecks
- ✅ Network de comunicação
- ✅ Volume persistente

---

## Como Usar

### 1. **Desenvolvimento Local (SQLite)**

```bash
cd backend
pip install -e .
alembic upgrade head
python -m scripts.seed_data
uvicorn app.main:app --reload
```

BD local: `surforecast_local.db`

### 2. **Production (PostgreSQL via Docker)**

```bash
docker-compose up --build
```

Migrations rodam automaticamente via Alembic.

### 3. **Criar Nova Migração**

```bash
alembic revision --autogenerate -m "Descrição das mudanças"
alembic upgrade head
```

---

## Estrutura de Diretórios

```
backend/
├── app/
│   ├── models/
│   │   ├── base.py           # BaseModel com timestamps
│   │   ├── user.py           # User model
│   │   ├── user_profile.py   # UserProfile model
│   │   ├── beach.py          # Beach model
│   │   ├── forecast.py       # Forecast model
│   │   └── __init__.py
│   ├── repositories/
│   │   ├── base.py           # BaseRepository (CRUD genérico)
│   │   ├── user.py           # UserRepository
│   │   ├── beach.py          # BeachRepository
│   │   ├── forecast.py       # ForecastRepository
│   │   └── __init__.py
│   ├── database.py           # Configuração SQLAlchemy
│   ├── config.py             # Variáveis de ambiente (atualizado)
│   ├── main.py               # FastAPI app (atualizado com lifespan)
│   ├── api/                  # Endpoints (existentes)
│   └── services/             # Serviços (existentes)
├── migrations/
│   ├── env.py                # Configurado para usar app.config
│   ├── versions/
│   │   └── 41b81d64b016_initial_schema.py  # Primeira migração
│   └── alembic.ini           # Atualizado
├── scripts/
│   ├── seed_data.py          # Script de seeding
│   └── __init__.py
├── tests/
│   ├── test_database_integration.py  # 7 testes DB
│   ├── test_forecast_service.py      # Existentes (19 testes)
│   ├── test_orientation_service.py   # Existentes (7 testes)
│   └── conftest.py
└── pyproject.toml            # Dependências atualizadas
```

---

## Próximos Passos

Agora que o BD está configurado, você pode:

1. **Implementar Endpoints de Usuário**
   ```python
   POST /api/users/register
   POST /api/users/login
   GET /api/users/profile
   PUT /api/users/profile
   ```

2. **Integrar Personalização**
   - Buscar `UserProfile` na BD
   - Aplicar `personalization_factor` ao forecast score

3. **Chat Orchestration**
   - Parsear pergunta do usuário
   - Buscar dados via repositories
   - Aplicar lógica de recomendação

4. **Cache com Redis** (opcional, futuro)
   - Cache de forecasts já calculados
   - Invalidação por tempo

---

## Testes

```bash
cd backend

# Todos os testes
pytest -v

# Apenas DB
pytest tests/test_database_integration.py -v

# Apenas services (sem DB)
pytest tests/test_forecast_service.py -v tests/test_orientation_service.py -v

# Coverage
pytest --cov=app --cov-report=html
```

**Resultado Atual**: 33/33 ✅ PASSING

---

## Arquitetura de Banco de Dados

```sql
users (id, email*, username*, password_hash, is_active, created_at, updated_at)
  ↓ (1-to-1)
user_profiles (id, user_id*, surf_style, skill_level, min_wave_height, max_wave_height, ...)
  
beaches (id, name, country, region, latitude, longitude*, beach_facing_azimuth, ...)
  ↓ (1-to-many)
forecasts (id, beach_id*, forecast_time, wave_height, wave_period, ..., base_score, final_score, ...)

* = indexed
```

---

## Variáveis de Ambiente Importantes

Seu `.env` atual:
```properties
DATABASE_URL=sqlite+aiosqlite:///./surforecast_local.db
DB_ECHO=False
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_RECYCLE=3600
```

Para produção com PostgreSQL:
```properties
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/surforecast_db
DB_ECHO=False
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_RECYCLE=3600
```

---

## Troubleshooting

| Erro | Solução |
|------|---------|
| `No such table` | `alembic upgrade head` |
| `Connection refused` | Verificar `DATABASE_URL` em `.env` |
| Testes falhando | `pip install -e .` |
| `asyncio` not found | `pip install pytest-asyncio` |

---

## Referências

- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic](https://alembic.sqlalchemy.org/)
- [FastAPI Lifespan](https://fastapi.tiangolo.com/advanced/events/)
- [PostgreSQL Connection Pooling](https://www.postgresql.org/docs/current/runtime-config-connection.html)

---

**Status**: ✅ **Pronto para produção**

Seu projeto agora tem:
- ✅ ORM SQLAlchemy async (Python 3.11+)
- ✅ Versionamento de BD com Alembic
- ✅ Repositórios para acesso a dados
- ✅ Modelos bem estruturados
- ✅ Suporte a SQLite (dev) e PostgreSQL (prod)
- ✅ Testes 100% passing
- ✅ Documentação completa

Qualquer dúvida, consulte os docs em `/docs` ou execute:

```bash
cd backend && python -c "from app.config import get_settings; print(get_settings())"
```
