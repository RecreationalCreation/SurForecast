# 📖 Backend SurForecast - Documentação Completa# 📖 Documentação Backend



**Versão:** 0.2.0  ## 🏗️ Arquitetura

**Status:** ✅ Supabase + Python SDK  

**Data:** 31 de outubro de 2025Backend do SurForecast é construído com:

- **Framework**: FastAPI

> 🔗 **Documentação principal está em:** [`../../backend/README.md`](../../backend/README.md) ⭐- **Database**: PostgreSQL com SQLAlchemy ORM

- **Async**: AsyncPG para conexões não-bloqueantes

---- **Migrations**: Alembic para versionamento do schema



## 🚀 Início Rápido## 📁 Estrutura



```bash```

# 1. Setupbackend/

cd backend├── app/

pip install -e .│   ├── main.py                 # Entrada FastAPI

│   ├── config.py               # Configurações

# 2. Configure .env│   ├── database.py             # Setup do DB

cp .env.example .env│   ├── api/                    # Endpoints

# Edite com suas credenciais Supabase│   │   ├── forecastApi.py

│   │   ├── beachOrientationApi.py

# 3. Testes│   │   └── personalizationApi.py

pytest tests/ -v│   ├── models/                 # SQLAlchemy models

│   │   ├── user.py

# 4. Execute│   │   ├── beach.py

uvicorn app.main:app --reload│   │   ├── forecast.py

```│   │   └── ...

│   ├── repositories/           # Acesso a dados

**Servidor:** http://localhost:8000  │   │   ├── user.py

**Documentação:** http://localhost:8000/docs│   │   ├── beach.py

│   │   └── ...

---│   ├── schemas/                # Validação (Pydantic)

│   └── services/               # Lógica de negócio

## 📊 Arquitetura (v0.2.0 - Supabase)│       ├── forecastService.py

│       └── ...

```├── migrations/                 # Alembic migrations

FastAPI Endpoints├── scripts/                    # Utilitários

    ↓├── tests/                      # Testes unitários

Services (Lógica de Negócio)└── requirements.txt

    ↓```

SupabaseClient Wrapper

    ↓## 🔄 Fluxo de Dados

Supabase SDK

    ↓```

PostgreSQL Database (Gerenciado)Request (HTTP)

```    ↓

API Endpoint (app/api/)

### Mudanças Recentes (v0.1.0 → v0.2.0)    ↓

Service (app/services/) [Lógica]

| Antes | Depois |    ↓

|-------|--------|Repository (app/repositories/) [Acesso DB]

| SQLAlchemy ORM + PostgreSQL local | Supabase SDK + PostgreSQL gerenciado |    ↓

| Repository Pattern | SupabaseClient direto |Model (app/models/) [SQLAlchemy]

| Alembic migrations | Supabase SQL Editor |    ↓

| 6 dependências DB | 2 dependências (supabase, gotrue) |Database (PostgreSQL)

```

---

## 🚀 Endpoints Principais

## 📁 Estrutura de Pastas

Veja `/docs` no servidor para documentação interativa.

```

backend/```

│GET /health                    - Status da API

├── app/GET /forecasts/               - Listar previsões

│   ├── main.py                       # Entrada FastAPIPOST /forecasts/              - Criar previsão

│   ├── config.py                     # ConfiguraçõesGET /beaches/                 - Listar praias

│   ├── api/                          # EndpointsPOST /beaches/                - Criar praia

│   ├── services/GET /users/                   - Listar usuários

│   │   ├── supabase_client.py        # ✨ Wrapper SupabasePOST /users/                  - Criar usuário

│   │   ├── forecastService.py```

│   │   ├── beachOrientationService.py

│   │   └── personalizationService.py## 🔧 Configuração

│   ├── schemas/                      # Validação Pydantic

│   ├── models/### Variáveis de Ambiente

│   │   └── documentation.py          # ✨ Modelos para referência

│   └── tasks/```bash

│DATABASE_URL=postgresql+asyncpg://user:pass@localhost/dbname

├── migrations/                       # DocumentaçãoBACKEND_PORT=8000

│   ├── schema.sqlDEBUG=False

│   └── supabase_migrations/```

│

├── tests/                            # 26/26 testes ✅### Connection Pool

│   ├── conftest.py

│   ├── test_forecast_service.py```python

│   ├── test_orientation_service.py# backend/app/database.py

│   └── test_supabase_mocking_examples.pypool_size=5              # Conexões permanentes

│max_overflow=10          # Conexões extras temporárias

├── README.md                         # Este arquivo (resumo)pool_recycle=3600        # Reciclar conexões a cada hora

├── pyproject.toml                    # Dependênciaspool_pre_ping=True       # Verificar conexão antes de usar

├── pytest.ini                        # Config testes```

├── .env.example                      # Template

└── Dockerfile## 🔄 Migrations

```

```bash

---cd backend



## 🔧 Configuração# Ver histórico

alembic history --verbose

### Variáveis de Ambiente (.env)

# Criar nova

```bashalembic revision --autogenerate -m "Description"

# Supabase

SUPABASE_URL=https://seu-projeto.supabase.co# Revisar (importante!)

SUPABASE_KEY=seu-anon-key-jwt# Editar: migrations/versions/xxxxx_description.py



# API Externa (Stormglass)# Aplicar

STORMGLASS_API_KEY=sua-chave-apialembic upgrade head



# Logging (opcional)# Reverter

LOG_LEVEL=INFOalembic downgrade -1

DEBUG=False```

```

## 🧪 Testes

**Onde encontrar:**

1. Acesse: https://app.supabase.com```bash

2. Selecione projeto# Todos

3. Settings → API → Project URL (SUPABASE_URL)pytest tests/ -v

4. Settings → API → anon public key (SUPABASE_KEY)

# Específico

---pytest tests/test_forecast_service.py::test_name -v



## 🎯 Endpoints Principais# Com cobertura

pytest --cov=app tests/

Documentação interativa: http://localhost:8000/docs```



### Previsões### Estrutura de Testes

```bash

GET /forecast/beach/{beach_id}?days=7```python

POST /forecast/generate# tests/conftest.py - Fixtures compartilhadas

POST /forecast/save# tests/test_*.py - Testes específicos

```

# Usar:

### Praias@pytest.mark.asyncio

```bashasync def test_something(async_db_session):

GET /beaches    # Seu teste aqui

GET /beach/{beach_id}/orientation    pass

POST /beaches```

```

## 📊 Banco de Dados

### Preferências

```bash### Tabelas Principais

GET /user/{user_id}/preferences

PUT /user/{user_id}/preferences| Tabela | Descrição |

```|--------|-----------|

| `users` | Contas de usuário |

---| `user_profiles` | Preferências de surf |

| `beaches` | Dados de praias |

## 🗄️ Banco de Dados (Supabase)| `forecasts` | Previsões de ondas |

| `saved_forecasts` | Previsões salvas |

### Criar Schema| `chat_messages` | Histórico de chat |

| `user_forecast_scores` | Scoring personalizado |

1. Acesse: https://app.supabase.com → SQL Editor

2. Execute:### Visualizar Dados



```sql```bash

-- Usuários# DBeaver (recomendado)

CREATE TABLE users (https://dbeaver.io/download/

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  email VARCHAR(255) NOT NULL UNIQUE,# pgAdmin (web)

  created_at TIMESTAMP DEFAULT NOW()http://localhost:5050

);

# psql (terminal)

-- Praiaspsql -h localhost -U surforecast -d surforecast_db

CREATE TABLE beaches (\dt                    # Listar tabelas

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),SELECT * FROM users;   # Ver dados

  name VARCHAR(255) NOT NULL,```

  latitude FLOAT,

  longitude FLOAT,## 🛠️ Scripts Úteis

  orientation FLOAT,

  created_at TIMESTAMP DEFAULT NOW()```bash

);# Limpar dados (truncate)

python scripts/clean_database.py

-- Previsões

CREATE TABLE forecasts (# Reset completo (drop + create)

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),python scripts/reset_postgres_db.py

  beach_id UUID REFERENCES beaches(id) ON DELETE CASCADE,

  timestamp TIMESTAMP,# Gerenciar migrations

  wave_height FLOAT,python scripts/clean_migration.py

  wave_period FLOAT,```

  wind_speed FLOAT,

  wind_direction FLOAT,## 🔐 Segurança

  created_at TIMESTAMP DEFAULT NOW()

);- ✅ `.env` não é commitado (veja `.gitignore`)

```- ✅ Usar variáveis de ambiente para dados sensíveis

- ✅ SQLAlchemy ORM protege contra SQL injection

### Usar no Código- ✅ Validação com Pydantic schemas



```python## 📚 Referência Rápida

from app.services.supabase_client import SupabaseClient

### FastAPI

client = SupabaseClient(settings.supabase_url, settings.supabase_key)

```python

# GETfrom fastapi import FastAPI, Depends, HTTPException

beaches = await client.get_beaches()from sqlalchemy.orm import Session



# INSERTapp = FastAPI()

new_beach = await client.insert_beach({

    "name": "Copacabana",@app.get("/items/")

    "latitude": -23.5,async def read_items(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):

    "longitude": -46.3    return db.query(Item).offset(skip).limit(limit).all()

})```



# UPDATE### SQLAlchemy

updated = await client.update_forecast(forecast_id, data)

```python

# DELETEfrom sqlalchemy import Column, String, Integer

await client.delete_forecast(forecast_id)from sqlalchemy.ext.declarative import declarative_base

```

Base = declarative_base()

---

class User(Base):

## 🧪 Testes    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

### Executar    name = Column(String)

```

```bash

# Todos### Pydantic

pytest tests/ -v

```python

# Específicofrom pydantic import BaseModel

pytest tests/test_forecast_service.py -v

class UserSchema(BaseModel):

# Com cobertura    id: int

pytest tests/ --cov=app    name: str

```    

    class Config:

### Resultado Atual        from_attributes = True

```

```

✅ test_forecast_service.py          11/26 ✓## 🆘 Troubleshooting

✅ test_orientation_service.py        7/26 ✓

✅ test_supabase_mocking_examples.py  8/26 ✓### "Connection refused"

────────────────────────────────────────────```bash

✅ TOTAL: 26/26 PASSANDO# Verificar se PostgreSQL está rodando

```docker-compose ps

docker-compose logs -f backend

### Mock Mode (Padrão)```



Testes usam mock por padrão - sem dependência de Supabase real:### "Table does not exist"

```bash

```python# Reset e reaplicar migrations

# conftest.pypython scripts/reset_postgres_db.py

@pytest.fixturealembic upgrade head

def mock_supabase_client():```

    return SupabaseClient(url="...", key="...", use_mock=True)

### Erro em migrações

# test_exemplo.py```bash

def test_forecast(mock_supabase_client):# Reverter última

    beaches = mock_supabase_client.get_beaches()alembic downgrade -1

    assert len(beaches) > 0  # ✅ Passa!

```# Remover e refazer

python scripts/clean_migration.py <version>

---alembic revision --autogenerate -m "New"

```

## 🌟 Workflows Comuns

## 📚 Documentos Relacionados

### Adicionar Novo Endpoint

- [Setup & Desenvolvimento](../setup/README.md)

1. **Schema** (`schemas/`)- [Histórico de Mudanças](../historical/)

2. **Service** (`services/`)

3. **Endpoint** (`api/`)---

4. **Teste** (`tests/`)

5. **Commit****Última atualização**: 30 de outubro de 2025


### Adicionar Nova Tabela

1. Criar em Supabase Dashboard
2. Adicionar métodos em `SupabaseClient`
3. Testar com mock mode
4. Documentar em `models/documentation.py`

### Executar Localmente

```bash
# Com reload automático
uvicorn app.main:app --reload

# Com variáveis custom
SUPABASE_URL=... SUPABASE_KEY=... uvicorn app.main:app --reload
```

---

## 🔍 Troubleshooting

### ImportError: repositories ou database

**Solução:** Foram removidos em v0.2.0. Use `SupabaseClient`:
```python
# ❌ Antigo
from app.repositories.forecast import ForecastRepository

# ✅ Novo
from app.services.supabase_client import SupabaseClient
```

### SUPABASE_URL inválido

**Solução:** Deve ser `https://seu-projeto.supabase.co`:
```bash
# ❌ Errado
postgresql+asyncpg://user:pass@localhost/db

# ✅ Correto
https://gkvevvpupouczcmhnjsp.supabase.co
```

### Testes falhando com APIError

**Solução:** Use mock mode (padrão em testes):
```bash
pytest tests/ -v  # Usa mock, passa sem Supabase real
```

### Conexão recusada localhost:5432

**Solução:** Não precisa PostgreSQL local! Supabase gerencia:
```bash
# ❌ Desnecessário
docker run -d postgres:14

# ✅ Use Supabase (na nuvem)
SUPABASE_URL=... uvicorn app.main:app --reload
```

---

## 📚 Referências Rápidas

| Tópico | Link |
|--------|------|
| FastAPI | https://fastapi.tiangolo.com |
| Supabase Docs | https://supabase.com/docs |
| Pydantic v2 | https://docs.pydantic.dev |
| pytest | https://docs.pytest.org |

---

## ✅ Checklist de Deploy

- [ ] Todos os testes: `pytest tests/ -v` ✅
- [ ] `.env` com credenciais Supabase
- [ ] Schema criado em Supabase Dashboard
- [ ] Variáveis de ambiente configuradas
- [ ] `pyproject.toml` versão atualizada

---

## 📞 Documentação Relacionada

- **[Documentação Principal](../../backend/README.md)** ⭐ COMPLETA
- **[Setup Local](./QUICK_START.md)**
- **[Histórico](../historical/INDEX.md)**

---

**Última atualização:** 31 de outubro de 2025  
**Versão:** 0.2.0 com Supabase  
**Status:** ✅ Production-ready
