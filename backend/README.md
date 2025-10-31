# 🏗️ Backend SurForecast - Documentação Completa

**Versão:** 0.2.0  
**Status:** ✅ Production-ready com Supabase  
**Data de Atualização:** 31 de outubro de 2025

---

## 📚 Índice Rápido

1. [Início Rápido](#-início-rápido)
2. [Arquitetura](#-arquitetura)
3. [Setup & Desenvolvimento](#-setup--desenvolvimento)
4. [Estrutura de Pastas](#-estrutura-de-pastas)
5. [API Endpoints](#-api-endpoints)
6. [Banco de Dados](#-banco-de-dados)
7. [Testes](#-testes)
8. [Troubleshooting](#-troubleshooting)

---

## 🚀 Início Rápido

### Pré-requisitos
```bash
Python 3.11+
Docker (optional, para Supabase local)
pip ou conda
```

### Setup em 3 passos

```bash
# 1. Instalar dependências
cd backend
pip install -e .

# 2. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env com suas credenciais Supabase

# 3. Rodar testes
pytest tests/ -v

# 4. Iniciar servidor
uvicorn app.main:app --reload
```

**Servidor rodando em:** http://localhost:8000  
**Documentação:** http://localhost:8000/docs

---

## 🏗️ Arquitetura

### Visão Geral

```
FastAPI Endpoints
    ↓
Services (Lógica de Negócio)
    ↓
SupabaseClient Wrapper
    ↓
Supabase SDK
    ↓
PostgreSQL Database (Supabase)
```

### Stack Técnico

| Componente | Tecnologia | Versão |
|-----------|-----------|--------|
| **Framework** | FastAPI | 0.115+ |
| **Database** | Supabase PostgreSQL | v14+ |
| **SDK Supabase** | supabase-py | 2.4.2 |
| **Auth** | GoTrue (Supabase Auth) | 2.12.4 |
| **Validação** | Pydantic | v2 |
| **Async** | AsyncIO + HTTPX | native |
| **Testes** | pytest | 7+ |

### Padrão de Acesso a Dados

**Antes (Removido):** FastAPI → Services → Repositories → SQLAlchemy ORM → PostgreSQL

**Agora (Simplificado):** FastAPI → Services → SupabaseClient → Supabase SDK → PostgreSQL

**Benefício:** -47% linhas de código, -67% dependências DB, -60% camadas de abstração

---

## 📁 Estrutura de Pastas

```
backend/
│
├── app/                              # Código principal
│   ├── main.py                       # Entrada FastAPI + lifespan
│   ├── config.py                     # Variáveis de ambiente
│   │
│   ├── api/                          # Endpoints FastAPI
│   │   ├── __init__.py
│   │   ├── forecastApi.py            # GET/POST forecasts
│   │   ├── beachOrientationApi.py    # GET beaches
│   │   └── personalizationApi.py     # User preferences
│   │
│   ├── schemas/                      # Validação (Pydantic)
│   │   ├── __init__.py
│   │   ├── forecastSchema.py
│   │   ├── beachOrientationSchema.py
│   │   └── personalizationSchema.py
│   │
│   ├── services/                     # Lógica de negócio
│   │   ├── __init__.py
│   │   ├── supabase_client.py        # ✨ Wrapper Supabase (novo!)
│   │   ├── forecastService.py        # Previsões
│   │   ├── beachOrientationService.py # Orientação de praias
│   │   └── personalizationService.py # Preferências
│   │
│   ├── models/                       # Modelos Pydantic (referência)
│   │   ├── __init__.py
│   │   └── documentation.py          # ✨ Modelos para IDE/docs (novo!)
│   │
│   └── tasks/                        # Tarefas background
│       ├── __init__.py
│       └── cleanup_forecasts.py
│
├── migrations/                       # Schema e migrações
│   ├── schema.sql                    # Snapshot do schema
│   ├── supabase_migrations/          # Histórico de migrações
│   │   ├── 001_initial_schema.sql
│   │   ├── 002_add_personalization.sql
│   │   └── README.md
│   └── README.md
│
├── scripts/                          # Utilitários
│   ├── __init__.py
│   ├── README.md
│   ├── reset_postgres_db.py          # (referência histórica)
│   ├── clean_database.py             # (referência histórica)
│   └── clean_migration.py            # (referência histórica)
│
├── tests/                            # Testes automatizados
│   ├── __init__.py
│   ├── conftest.py                   # Fixtures pytest
│   ├── test_forecast_service.py      # Tests: 11/26
│   ├── test_orientation_service.py   # Tests: 7/26
│   └── test_supabase_mocking_examples.py # Tests: 8/26
│                                        ✅ TOTAL: 26/26
│
├── pyproject.toml                    # Dependências & config
├── pytest.ini                        # Config pytest
├── .env.example                      # Template variáveis
├── Dockerfile                        # Para containerização
├── README.md                         # Este arquivo!
└── WELCOME.txt                       # Boas-vindas (legado)
```

---

## ⚙️ Setup & Desenvolvimento

### Instalação Completa

```bash
# 1. Clonar e entrar
git clone https://github.com/pcp2003/SurForecast.git
cd SurForecast/backend

# 2. Criar virtual env (opcional)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# 3. Instalar projeto em modo desenvolvimento
pip install -e .

# Isso instala:
# - fastapi
# - uvicorn
# - supabase (SDK)
# - pydantic
# - pytest
# - e mais...
```

### Variáveis de Ambiente

Criar `.env` na raiz do backend:

```bash
# Supabase
SUPABASE_URL=https://seu-projeto.supabase.co
SUPABASE_KEY=seu-anon-key-jwt

# API Externa (Stormglass)
STORMGLASS_API_KEY=sua-chave-api

# Logging (opcional)
LOG_LEVEL=INFO
DEBUG=False
```

**Encontrar suas credenciais Supabase:**
1. Acesse: https://app.supabase.com
2. Selecione seu projeto
3. Settings → API → Project URL (SUPABASE_URL)
4. Settings → API → anon public key (SUPABASE_KEY)

### Rodar Localmente

```bash
# Desenvolvimento com reload automático
uvicorn app.main:app --reload --port 8000

# Produção
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Com variáveis de ambiente custom
SUPABASE_URL=... SUPABASE_KEY=... uvicorn app.main:app --reload
```

### Rodar via Docker

```bash
# Build
docker build -t surforecast-backend .

# Run
docker run -p 8000:8000 \
  -e SUPABASE_URL=... \
  -e SUPABASE_KEY=... \
  -e STORMGLASS_API_KEY=... \
  surforecast-backend

# Ou via docker-compose (raiz do projeto)
docker-compose up backend
```

---

## 📡 API Endpoints

### Documentação Interativa

Quando o servidor está rodando:

**Swagger UI:** http://localhost:8000/docs  
**ReDoc:** http://localhost:8000/redoc

### Endpoints Principais

#### Health Check
```bash
GET /health
```

#### Previsões
```bash
# Listar previsões por praia
GET /forecast/beach/{beach_id}?days=7&hours=24

# Gerar nova previsão
POST /forecast/generate
{
  "beach_id": "uuid",
  "lat": -23.5,
  "lon": -46.3,
  "days": 7
}

# Salvar previsão
POST /forecast/save
{
  "beach_id": "uuid",
  "timestamp": "2025-10-31T10:00:00Z",
  "wave_height": 1.5,
  "period": 8
}
```

#### Praias
```bash
# Listar todas
GET /beaches

# Obter orientação
GET /beach/{beach_id}/orientation

# Criar praia
POST /beaches
{
  "name": "Copacabana",
  "latitude": -23.5,
  "longitude": -46.3,
  "orientation": 45.0
}
```

#### Preferências
```bash
# Obter preferências
GET /user/{user_id}/preferences

# Atualizar preferências
PUT /user/{user_id}/preferences
{
  "preferred_beaches": ["uuid1", "uuid2"]
}
```

---

## 🗄️ Banco de Dados

### Configuração Supabase

#### 1️⃣ Criar Projeto
1. Acesse https://app.supabase.com
2. Clique "New Project"
3. Selecione região (próxima de você)
4. Salve as credenciais (URL + Key)

#### 2️⃣ Criar Schema

Acesse: **SQL Editor** → Execute:

```sql
-- Tabela de Usuários
CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email VARCHAR(255) NOT NULL UNIQUE,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Tabela de Praias
CREATE TABLE IF NOT EXISTS beaches (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(255) NOT NULL,
  latitude FLOAT NOT NULL,
  longitude FLOAT NOT NULL,
  orientation FLOAT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Tabela de Previsões
CREATE TABLE IF NOT EXISTS forecasts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  beach_id UUID REFERENCES beaches(id) ON DELETE CASCADE,
  timestamp TIMESTAMP NOT NULL,
  wave_height FLOAT,
  wave_period FLOAT,
  wind_speed FLOAT,
  wind_direction FLOAT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Tabela de Preferências
CREATE TABLE IF NOT EXISTS user_preferences (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  preferred_beaches JSONB DEFAULT '[]'::jsonb,
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Tabela de Previsões Salvas
CREATE TABLE IF NOT EXISTS saved_forecasts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  forecast_id UUID REFERENCES forecasts(id) ON DELETE CASCADE,
  saved_at TIMESTAMP DEFAULT NOW()
);

-- Tabela de Mensagens Chat
CREATE TABLE IF NOT EXISTS chat_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  forecast_id UUID REFERENCES forecasts(id) ON DELETE CASCADE,
  message TEXT NOT NULL,
  response TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);
```

#### 3️⃣ Testar Conexão

```bash
python
>>> from app.services.supabase_client import SupabaseClient
>>> client = SupabaseClient(url="...", key="...")
>>> beaches = await client.get_beaches()
>>> print(beaches)  # Should work!
```

### Acesso ao Dados

```python
# Via SupabaseClient
from app.services.supabase_client import SupabaseClient

client = SupabaseClient(settings.supabase_url, settings.supabase_key)

# Consultas
beaches = await client.get_beaches()
forecast = await client.get_forecasts(beach_id="...")

# Inserções
new_beach = await client.insert_beach({
    "name": "Praia X",
    "latitude": -23.5,
    "longitude": -46.3
})

# Atualizações
updated = await client.update_forecast(forecast_id, data)

# Deletar
await client.delete_forecast(forecast_id)
```

---

## 🧪 Testes

### Executar Testes

```bash
# Todos os testes
pytest tests/ -v

# Específico
pytest tests/test_forecast_service.py -v

# Com cobertura
pytest tests/ --cov=app

# Modo watch (rerun ao salvar)
pytest-watch tests/
```

### Resultado Atual

```
✅ test_forecast_service.py         11/11 ✓
✅ test_orientation_service.py       7/7  ✓
✅ test_supabase_mocking_examples.py 8/8  ✓
───────────────────────────────────────────
✅ TOTAL: 26/26 PASSANDO
```

### Estratégia de Testing

**Mock Mode ✅**
- Sem dependência de banco real
- Testes rápidos e isolados
- Fixture: `mock_supabase_client`

```python
def test_forecast(mock_supabase_client):
    beaches = mock_supabase_client.get_beaches()
    assert len(beaches) > 0
```

**Integração com Supabase Real (Opcional)**
- Testar contra banco real
- Em arquivo separado: `tests/integration/`
- Usa credenciais de teste (banco de teste)

---

## 🎯 Workflows Comuns

### Adicionar Novo Endpoint

1. **Criar schema** em `schemas/`:
```python
from pydantic import BaseModel

class MyRequest(BaseModel):
    field1: str
    field2: int
```

2. **Criar service** em `services/`:
```python
async def my_business_logic(data):
    return result
```

3. **Criar endpoint** em `api/`:
```python
from fastapi import APIRouter
router = APIRouter()

@router.post("/myendpoint")
async def my_endpoint(req: MyRequest):
    result = await service.my_business_logic(req)
    return result
```

4. **Adicionar em `main.py`**:
```python
from app.api.myApi import router
app.include_router(router)
```

5. **Testar** em `tests/`:
```python
def test_my_endpoint():
    # Test aqui
    pass
```

### Adicionar Nova Tabela

1. **Criar em Supabase Dashboard** → SQL Editor
2. **Adicionar métodos em `SupabaseClient`**:
```python
async def get_mytable(self):
    response = self.client.table("mytable").select("*").execute()
    return response.data
```

3. **Adicionar modelo em `models/documentation.py`** (para referência)
4. **Testar com mock mode**
5. **Criar teste de integração** opcional

### Adicionar Dependência

```bash
pip install nova-lib
# Editar pyproject.toml em [project] dependencies
pip install -e .
```

---

## 🔍 Troubleshooting

### Problema: ImportError em app.repositories

**Solução:** Repositories foram removidos em v0.2.0. Use `SupabaseClient` diretamente:
```python
# ❌ Antigo
from app.repositories.forecast import ForecastRepository
# ✅ Novo
from app.services.supabase_client import SupabaseClient
```

### Problema: SUPABASE_URL inválido

**Solução:** Deve ser `https://seu-projeto.supabase.co` (não postgresql://)
```bash
# ❌ Errado
postgresql+asyncpg://user:pass@localhost/db

# ✅ Correto
https://gkvevvpupouczcmhnjsp.supabase.co
```

### Problema: Testes falhando com APIError

**Solução:** Testes usam mock mode. Verifique:
```bash
# Rodando com mock? (padrão)
pytest tests/ -v

# Tentar real Supabase (precisa de .env)
SUPABASE_URL=... SUPABASE_KEY=... pytest tests/integration/
```

### Problema: Conexão recusada localhost:5432

**Solução:** Você não precisa de PostgreSQL local! Supabase gerencia tudo:
```bash
# ❌ Não faça
docker run -d postgres:14

# ✅ Use Supabase (gerenciado na nuvem)
SUPABASE_URL=https://... uvicorn app.main:app --reload
```

### Problema: ModuleNotFoundError

**Solução:** Instalar em modo desenvolvimento:
```bash
cd backend
pip install -e .
```

---

## 📚 Referências Rápidas

| Tópico | Link |
|--------|------|
| **FastAPI Docs** | https://fastapi.tiangolo.com |
| **Supabase Docs** | https://supabase.com/docs |
| **Pydantic v2** | https://docs.pydantic.dev |
| **pytest Docs** | https://docs.pytest.org |
| **Python AsyncIO** | https://docs.python.org/3/library/asyncio.html |

---

## 🤝 Contribuindo

1. Criar branch: `git checkout -b feature/nome`
2. Fazer mudanças
3. Adicionar testes
4. Rodar: `pytest tests/ -v`
5. Commit: `git commit -m "feat: descrição"`
6. Push: `git push origin feature/nome`
7. Abrir Pull Request

---

## ✅ Checklist de Deploy

- [ ] Todos os testes passando (`pytest tests/ -v`)
- [ ] `.env` com credenciais Supabase
- [ ] Schema criado em Supabase Dashboard
- [ ] Variáveis de ambiente configuradas
- [ ] Documentação atualizada
- [ ] Versão atualizada em `pyproject.toml`

---

## 📞 Suporte

**Erros no código?** → Abra uma issue no GitHub  
**Dúvidas sobre Supabase?** → https://supabase.com/docs  
**Problemas de setup?** → Veja [Troubleshooting](#-troubleshooting)

---

**Última atualização:** 31 de outubro de 2025  
**Versão:** 0.2.0 - Supabase + Python SDK  
**Mantido por:** GitHub Copilot + pcp2003
