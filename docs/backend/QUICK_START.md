# 🚀 Quick Start - Backend SurForecast````markdown

# 🚀 Quick Start - Backend

> **v0.2.0 - Supabase + Python SDK**

> **Backend:** FastAPI + PostgreSQL rodando no Docker

---

---

## ⚡ Início Rápido (5 minutos)

## ⚡ Início Rápido (5 minutos)

### 1️⃣ Instalar e Setup

```bash

```bash# 1. Na raiz do projeto, inicie Docker Compose

cd backenddocker-compose up -d



# Instalar dependências# 2. Aguarde logs do backend

pip install -e .docker-compose logs -f backend



# Copiar template de variáveis# Procure por: "✅ Database initialized and migrations applied!"

cp .env.example .env

# 3. Backend está pronto em:

# Editar .env com suas credenciais Supabase# API: http://localhost:8000

# (abra o arquivo e preencha SUPABASE_URL e SUPABASE_KEY)# Docs: http://localhost:8000/docs

```# Database: localhost:5432

```

### 2️⃣ Testar

---

```bash

# Rodar testes (26/26 devem passar)## 📍 Visualizar Dados do Database

pytest tests/ -v

```### Opção 1: DBeaver (Recomendado)

```

### 3️⃣ Executar Servidor1. Baixe: https://dbeaver.io/download/

2. Nova conexão: PostgreSQL

```bash3. Host: localhost

# Desenvolvimento com reload automático4. Port: 5432

uvicorn app.main:app --reload5. User: surforecast

6. Password: surforecast_dev

# Ou com variáveis diretas7. Database: surforecast_db

SUPABASE_URL=https://... SUPABASE_KEY=... uvicorn app.main:app --reload```

```

### Opção 2: pgAdmin (Web)

### 4️⃣ Acessar```

URL: http://localhost:5050

```Email: admin@admin.com

API: http://localhost:8000Password: admin

Documentação: http://localhost:8000/docs```

ReDoc: http://localhost:8000/redoc

```### Opção 3: psql (Terminal)

```bash

---psql -h localhost -U surforecast -d surforecast_db



## 📍 Configurar Supabase# Dentro do psql

\dt              # Listar tabelas

### Obter CredenciaisSELECT * FROM users;  # Ver dados

SELECT COUNT(*) FROM forecasts;  # Contar previsões

1. Acesse: https://app.supabase.com\q              # Sair

2. Selecione seu projeto```

3. Vá para: **Settings** → **API**

4. Copie:---

   - **Project URL** → `SUPABASE_URL`

   - **anon public** → `SUPABASE_KEY`## 🔧 Tarefas Comuns



### Arquivo .env### Criar Nova Migração



```bash```bash

# .env (não commitar!)cd backend

SUPABASE_URL=https://seu-projeto.supabase.co

SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...# Editar modelo em app/models/

STORMGLASS_API_KEY=sua-chave-aqui# Depois:

```alembic revision --autogenerate -m "Description da mudança"



### Criar Schema# Revisar arquivo criado em migrations/versions/



1. Acesse: https://app.supabase.com → **SQL Editor**# Aplicar

2. Clique: **New Query**alembic upgrade head

3. Cole e execute:```



```sql### Testar

-- Usuários

CREATE TABLE users (```bash

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),cd backend

  email VARCHAR(255) UNIQUE NOT NULL,pytest tests/ -v

  created_at TIMESTAMP DEFAULT NOW()

);# Teste específico

pytest tests/test_forecast_service.py::test_name -v

-- Praias```

CREATE TABLE beaches (

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),### Limpar Dados

  name VARCHAR(255) NOT NULL,

  latitude FLOAT,```bash

  longitude FLOAT,cd backend

  orientation FLOAT,

  created_at TIMESTAMP DEFAULT NOW()# Remover dados mas manter schema

);python scripts/clean_database.py



-- Previsões# Reset completo (drop + create)

CREATE TABLE forecasts (python scripts/reset_postgres_db.py

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  beach_id UUID REFERENCES beaches(id) ON DELETE CASCADE,# Reaplicar migrations

  timestamp TIMESTAMP,alembic upgrade head

  wave_height FLOAT,```

  wave_period FLOAT,

  wind_speed FLOAT,### Desfazer Última Migration

  wind_direction FLOAT,

  created_at TIMESTAMP DEFAULT NOW()```bash

);cd backend

alembic downgrade -1

-- Preferências```

CREATE TABLE user_preferences (

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),---

  user_id UUID REFERENCES users(id) ON DELETE CASCADE,

  preferred_beaches JSONB DEFAULT '[]'::jsonb,## 📊 Estrutura do Backend

  updated_at TIMESTAMP DEFAULT NOW()

);```

backend/

-- Previsões Salvas├── app/

CREATE TABLE saved_forecasts (│   ├── main.py           # Entrada FastAPI

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),│   ├── config.py         # Configurações

  user_id UUID REFERENCES users(id) ON DELETE CASCADE,│   ├── database.py       # Setup do PostgreSQL

  forecast_id UUID REFERENCES forecasts(id) ON DELETE CASCADE,│   ├── api/              # Endpoints

  saved_at TIMESTAMP DEFAULT NOW()│   ├── models/           # Modelos SQLAlchemy

);│   ├── repositories/     # Acesso a dados

│   ├── schemas/          # Validação Pydantic

-- Chat│   └── services/         # Lógica de negócio

CREATE TABLE chat_messages (├── migrations/           # Alembic versions

  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),├── scripts/              # Utilitários

  user_id UUID REFERENCES users(id) ON DELETE CASCADE,├── tests/                # Testes unitários

  forecast_id UUID REFERENCES forecasts(id) ON DELETE CASCADE,└── requirements.txt

  message TEXT NOT NULL,```

  response TEXT,

  created_at TIMESTAMP DEFAULT NOW()---

);

```## 🎯 Próximas Ações



---- [ ] Explorar endpoints em http://localhost:8000/docs

- [ ] Visualizar dados no DBeaver

## 🎯 Testar Endpoints- [ ] Executar testes: `pytest tests/ -v`

- [ ] Criar primeira migração

### Com cURL- [ ] Implementar feature nova



```bash---

# Health check

curl http://localhost:8000/health## 📚 Documentação Completa



# Listar praiasVeja [docs/backend/README.md](../../docs/backend/README.md) para detalhes técnicos completos.

curl http://localhost:8000/beaches

```---



### Com Swagger (Recomendado)**Pronto para desenvolver! 🚀**



1. Abra: http://localhost:8000/docs````
2. Clique em um endpoint
3. Clique: "Try it out"
4. Preencha dados
5. Clique: "Execute"

---

## 📊 Estrutura do Backend

```
backend/
├── app/
│   ├── main.py                 # Entrada FastAPI
│   ├── config.py               # Configurações
│   ├── api/                    # Endpoints (routers)
│   ├── services/
│   │   ├── supabase_client.py  # ✨ Wrapper Supabase
│   │   └── *.py                # Lógica de negócio
│   ├── schemas/                # Validação Pydantic
│   ├── models/
│   │   └── documentation.py    # ✨ Modelos para referência
│   └── tasks/                  # Tarefas background
│
├── migrations/                 # Documentação
│   ├── schema.sql              # Snapshot do schema
│   └── supabase_migrations/    # Histórico
│
├── tests/                      # Testes (26/26 ✅)
│   ├── conftest.py             # Fixtures compartilhadas
│   ├── test_forecast_service.py
│   ├── test_orientation_service.py
│   └── test_supabase_mocking_examples.py
│
├── pyproject.toml              # Dependências & config
├── pytest.ini                  # Config pytest
├── .env.example                # Template variáveis
└── Dockerfile                  # Para containerização
```

---

## 🔧 Tarefas Comuns

### Rodar Testes

```bash
cd backend

# Todos
pytest tests/ -v

# Específico
pytest tests/test_forecast_service.py -v

# Com cobertura
pytest tests/ --cov=app
```

**Resultado:** ✅ 26/26 testes passando

### Adicionar Endpoint

```python
# 1. Criar schema (schemas/meu_schema.py)
from pydantic import BaseModel

class MeuRequest(BaseModel):
    campo1: str
    campo2: int

# 2. Criar service (services/meu_service.py)
async def minha_logica(dados):
    return resultado

# 3. Criar endpoint (api/meu_api.py)
from fastapi import APIRouter
router = APIRouter()

@router.post("/meu-endpoint")
async def meu_endpoint(req: MeuRequest):
    return await service.minha_logica(req)

# 4. Adicionar em main.py
from app.api.meu_api import router
app.include_router(router)

# 5. Testar em http://localhost:8000/docs
```

### Usar Supabase no Código

```python
from app.services.supabase_client import SupabaseClient

client = SupabaseClient(url, key)

# SELECT
beaches = await client.get_beaches()
forecast = await client.get_forecasts(beach_id="...")

# INSERT
await client.insert_beach({"name": "...", "lat": ..., "lon": ...})

# UPDATE
await client.update_forecast(forecast_id, {...})

# DELETE
await client.delete_forecast(forecast_id)
```

### Testar com Mock

```python
# conftest.py já tem fixtures de mock
# Use em seus testes:

def test_algo(mock_supabase_client):
    # mock_supabase_client usa dados fake
    beaches = mock_supabase_client.get_beaches()
    assert len(beaches) > 0  # ✅ Passa!
```

---

## 🌐 Conectar Frontend

```javascript
// frontend/src/api/client.ts
const API_URL = "http://localhost:8000";

// Health check
fetch(`${API_URL}/health`)
  .then(r => r.json())
  .then(console.log);
```

---

## 🆘 Troubleshooting

### ❌ ModuleNotFoundError

```bash
# Solução: Instalar em modo desenvolvimento
cd backend
pip install -e .
```

### ❌ SUPABASE_URL não encontrado

```bash
# Solução: Verificar .env
cat .env

# Deve ter:
SUPABASE_URL=https://...
SUPABASE_KEY=eyJ...
```

### ❌ Testes falhando

```bash
# Solução: Testes usam mock, não precisam de Supabase real
pytest tests/ -v

# Se ainda falhar:
pytest tests/test_forecast_service.py -v -s  # Ver output
```

### ❌ Porta 8000 em uso

```bash
# Solução: Usar porta diferente
uvicorn app.main:app --reload --port 8001
```

### ❌ ImportError: cannot import name

```bash
# Solução: Repos removidos em v0.2.0
# ❌ Antigo
from app.repositories import ForecastRepository

# ✅ Novo
from app.services.supabase_client import SupabaseClient
```

---

## 📚 Próximas Ações

- [ ] Setup Supabase (5 min)
- [ ] Criar schema (5 min)
- [ ] Testar endpoints (http://localhost:8000/docs)
- [ ] Criar seu primeiro endpoint
- [ ] Adicionar testes
- [ ] Deploy! 🚀

---

## 🔗 Referências

- **[Documentação Completa](../../backend/README.md)** ⭐
- **[Backend README](./README.md)**
- **Swagger:** http://localhost:8000/docs (quando rodando)
- **FastAPI:** https://fastapi.tiangolo.com
- **Supabase:** https://supabase.com/docs

---

**Pronto para desenvolver! 🎉**

_v0.2.0 | 31 de outubro de 2025_
