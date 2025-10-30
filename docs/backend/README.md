# 📖 Documentação Backend

## 🏗️ Arquitetura

Backend do SurForecast é construído com:
- **Framework**: FastAPI
- **Database**: PostgreSQL com SQLAlchemy ORM
- **Async**: AsyncPG para conexões não-bloqueantes
- **Migrations**: Alembic para versionamento do schema

## 📁 Estrutura

```
backend/
├── app/
│   ├── main.py                 # Entrada FastAPI
│   ├── config.py               # Configurações
│   ├── database.py             # Setup do DB
│   ├── api/                    # Endpoints
│   │   ├── forecastApi.py
│   │   ├── beachOrientationApi.py
│   │   └── personalizationApi.py
│   ├── models/                 # SQLAlchemy models
│   │   ├── user.py
│   │   ├── beach.py
│   │   ├── forecast.py
│   │   └── ...
│   ├── repositories/           # Acesso a dados
│   │   ├── user.py
│   │   ├── beach.py
│   │   └── ...
│   ├── schemas/                # Validação (Pydantic)
│   └── services/               # Lógica de negócio
│       ├── forecastService.py
│       └── ...
├── migrations/                 # Alembic migrations
├── scripts/                    # Utilitários
├── tests/                      # Testes unitários
└── requirements.txt
```

## 🔄 Fluxo de Dados

```
Request (HTTP)
    ↓
API Endpoint (app/api/)
    ↓
Service (app/services/) [Lógica]
    ↓
Repository (app/repositories/) [Acesso DB]
    ↓
Model (app/models/) [SQLAlchemy]
    ↓
Database (PostgreSQL)
```

## 🚀 Endpoints Principais

Veja `/docs` no servidor para documentação interativa.

```
GET /health                    - Status da API
GET /forecasts/               - Listar previsões
POST /forecasts/              - Criar previsão
GET /beaches/                 - Listar praias
POST /beaches/                - Criar praia
GET /users/                   - Listar usuários
POST /users/                  - Criar usuário
```

## 🔧 Configuração

### Variáveis de Ambiente

```bash
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/dbname
BACKEND_PORT=8000
DEBUG=False
```

### Connection Pool

```python
# backend/app/database.py
pool_size=5              # Conexões permanentes
max_overflow=10          # Conexões extras temporárias
pool_recycle=3600        # Reciclar conexões a cada hora
pool_pre_ping=True       # Verificar conexão antes de usar
```

## 🔄 Migrations

```bash
cd backend

# Ver histórico
alembic history --verbose

# Criar nova
alembic revision --autogenerate -m "Description"

# Revisar (importante!)
# Editar: migrations/versions/xxxxx_description.py

# Aplicar
alembic upgrade head

# Reverter
alembic downgrade -1
```

## 🧪 Testes

```bash
# Todos
pytest tests/ -v

# Específico
pytest tests/test_forecast_service.py::test_name -v

# Com cobertura
pytest --cov=app tests/
```

### Estrutura de Testes

```python
# tests/conftest.py - Fixtures compartilhadas
# tests/test_*.py - Testes específicos

# Usar:
@pytest.mark.asyncio
async def test_something(async_db_session):
    # Seu teste aqui
    pass
```

## 📊 Banco de Dados

### Tabelas Principais

| Tabela | Descrição |
|--------|-----------|
| `users` | Contas de usuário |
| `user_profiles` | Preferências de surf |
| `beaches` | Dados de praias |
| `forecasts` | Previsões de ondas |
| `saved_forecasts` | Previsões salvas |
| `chat_messages` | Histórico de chat |
| `user_forecast_scores` | Scoring personalizado |

### Visualizar Dados

```bash
# DBeaver (recomendado)
https://dbeaver.io/download/

# pgAdmin (web)
http://localhost:5050

# psql (terminal)
psql -h localhost -U surforecast -d surforecast_db
\dt                    # Listar tabelas
SELECT * FROM users;   # Ver dados
```

## 🛠️ Scripts Úteis

```bash
# Limpar dados (truncate)
python scripts/clean_database.py

# Reset completo (drop + create)
python scripts/reset_postgres_db.py

# Gerenciar migrations
python scripts/clean_migration.py
```

## 🔐 Segurança

- ✅ `.env` não é commitado (veja `.gitignore`)
- ✅ Usar variáveis de ambiente para dados sensíveis
- ✅ SQLAlchemy ORM protege contra SQL injection
- ✅ Validação com Pydantic schemas

## 📚 Referência Rápida

### FastAPI

```python
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

app = FastAPI()

@app.get("/items/")
async def read_items(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    return db.query(Item).offset(skip).limit(limit).all()
```

### SQLAlchemy

```python
from sqlalchemy import Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String)
```

### Pydantic

```python
from pydantic import BaseModel

class UserSchema(BaseModel):
    id: int
    name: str
    
    class Config:
        from_attributes = True
```

## 🆘 Troubleshooting

### "Connection refused"
```bash
# Verificar se PostgreSQL está rodando
docker-compose ps
docker-compose logs -f backend
```

### "Table does not exist"
```bash
# Reset e reaplicar migrations
python scripts/reset_postgres_db.py
alembic upgrade head
```

### Erro em migrações
```bash
# Reverter última
alembic downgrade -1

# Remover e refazer
python scripts/clean_migration.py <version>
alembic revision --autogenerate -m "New"
```

## 📚 Documentos Relacionados

- [Setup & Desenvolvimento](../setup/README.md)
- [Histórico de Mudanças](../historical/)

---

**Última atualização**: 30 de outubro de 2025
