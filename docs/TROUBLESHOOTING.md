# SurfForecast - Troubleshooting Guide

## 🔧 Problemas Comuns e Soluções

### ❌ Erro: `ModuleNotFoundError: No module named 'asyncpg'`

**Problema**: Você está tentando rodar com PostgreSQL mas não tem o driver instalado.

**Solução**:
```bash
pip install asyncpg
```

Ou instale todas as dependências:
```bash
cd backend
pip install -e .
```

---

### ❌ Erro: `sqlite3.OperationalError: no such table: users`

**Problema**: As migrações não foram aplicadas.

**Solução**:
```bash
alembic upgrade head
```

Verifique o status:
```bash
alembic current
```

---

### ❌ Erro: `connection refused` ao rodar backend

**Problema**: Banco de dados não está acessível.

**Solução**:

Para **SQLite** (desenvolvimento):
- Verifique que `.env` tem: `DATABASE_URL=sqlite+aiosqlite:///./surforecast_local.db`
- O arquivo `surforecast_local.db` deve estar em `backend/`

Para **PostgreSQL** (produção):
```bash
# Verifique que PostgreSQL está rodando
docker-compose up postgres

# Ou localmente
psql -h localhost -U postgres -d surforecast_db
```

---

### ❌ Erro: `Connection pool overflow`

**Problema**: Muitas conexões simultâneas e o pool está cheio.

**Solução**: Aumente o pool em `.env`:
```properties
DB_POOL_SIZE=20          # Aumentar de 5 para 20
DB_MAX_OVERFLOW=20       # Aumentar de 10 para 20
```

Depois reinicie o backend.

---

### ❌ Erro: `Timeout waiting for idle object`

**Problema**: Conexões estão expirando muito rápido.

**Solução**: Aumente o tempo de reciclagem em `.env`:
```properties
DB_POOL_RECYCLE=7200     # Aumentar de 3600 (1h) para 2h
```

---

### ❌ Erro: `asyncio test 'test_xyz' requested async @pytest.fixture in strict mode`

**Problema**: pytest-asyncio não está configurado corretamente.

**Solução**: Certifique-se de ter:
1. `pytest-asyncio` instalado
2. Em `pytest.ini`:
```ini
markers =
    asyncio: marks tests as async
```
3. Em testes use `@pytest_asyncio.fixture`:
```python
from pytest_asyncio import fixture

@fixture
async def db_session():
    ...
```

---

### ❌ Erro: `stale element reference` em testes

**Problema**: Objeto da BD foi modificado em outra transação.

**Solução**: Use `await session.refresh(obj)`:
```python
user = await repo.get_by_id(1)
# Modificações externas podem ter acontecido
await session.refresh(user)
```

---

### ❌ Erro: `Foreign key constraint failed`

**Problema**: Tentando inserir registro com FK inválida.

**Solução**: Certifique-se que a entidade pai existe:
```python
beach = await beach_repo.get_by_id(1)
if not beach:
    raise ValueError("Beach does not exist")

forecast = await forecast_repo.create(
    beach_id=beach.id,  # ✅ Correto
    ...
)
```

---

### ❌ Erro: `Migrations conflict / duplicate revision`

**Problema**: Duas migrações com o mesmo hash.

**Solução**:
```bash
# Ver histórico
alembic history

# Se conflitado, deletar arquivo de migração ruim
# em migrations/versions/ e gerar de novo:
alembic revision --autogenerate -m "Descrição"
```

---

### ❌ Backend inicia mas endpoints retornam erro

**Problema**: Lifespan events falharam silenciosamente.

**Solução**: Verifique os logs do FastAPI:
```bash
# Com logging habilitado
uvicorn app.main:app --reload --log-level debug
```

Ou verifique o status de inicialização:
```python
# Em app/main.py
logger.info("Starting SurfForecast API...")
# Se não vir isso no output, lifespan falhou
```

---

### ❌ Testes passam mas aplicação falha

**Problema**: Ambiente de testes (SQLite in-memory) funciona, produção (PostgreSQL) não.

**Solução**: Teste com PostgreSQL localmente:
```bash
docker run -e POSTGRES_PASSWORD=test -d -p 5432:5432 postgres:15
# Atualize .env
DATABASE_URL=postgresql+asyncpg://postgres:test@localhost:5432/postgres
pytest tests/test_database_integration.py -v
```

---

### ❌ Erro: `Duplicate key value violates unique constraint`

**Problema**: Tentando inserir usuário/beach com email/coordenadas duplicadas.

**Solução**: Verifique se existe antes de inserir:
```python
existing = await user_repo.get_by_email("test@example.com")
if existing:
    return existing

user = await user_repo.create(email="test@example.com", ...)
```

---

### ❌ Docker container exitado imediatamente

**Problema**: Backend container para logo após iniciar.

**Solução**: Verifique os logs:
```bash
docker-compose logs backend
```

Problemas comuns:
- DATABASE_URL inválida
- Alembic migration falhou
- Import error no código Python

Solução:
```bash
docker-compose down
docker-compose build --no-cache
docker-compose up
```

---

### ❌ Seed data falha com "Table already exists"

**Problema**: Base de dados não está limpa.

**Solução**: Limpe e recrie:
```bash
# SQLite
rm surforecast_local.db
alembic upgrade head
python -m scripts.seed_data

# PostgreSQL
dropdb -U postgres surforecast_db
createdb -U postgres surforecast_db
alembic upgrade head
python -m scripts.seed_data
```

---

### ❌ Erro ao tentar fazer query: `object has no attribute 'id'`

**Problema**: Objeto foi expulso da sessão ou não foi commitado.

**Solução**: Commit explicitamente:
```python
repo = UserRepository(session)
user = await repo.create(email="test@example.com", ...)
await repo.commit()  # ✅ Necessário para usar o ID depois

print(user.id)  # ✅ Agora funciona
```

---

### ❌ Performance lenta em queries grandes

**Problema**: Muitos resultados, sem paginação.

**Solução**: Adicione limit e offset:
```python
# Ruim: busca 1 milhão de registros
forecasts = await repo.get_all()

# Bem: busca apenas 100, depois próximos 100
forecasts = await repo.get_all(limit=100, offset=0)
forecasts_page2 = await repo.get_all(limit=100, offset=100)
```

---

### ❌ Erro: `You must call configure_python_environment first`

**Problema**: Python environment não foi configurado no VS Code.

**Solução**: Se estiver usando GitHub Copilot tools, chame:
```python
from app.config import get_settings
settings = get_settings()
print(settings.database_url)
```

---

### ✅ Como Debugar Queries SQL

Se quiser ver as queries SQL sendo executadas:

1. Atualize `.env`:
```properties
DB_ECHO=True
```

2. Reinicie o backend

Agora você verá todas as queries SQL no console:
```sql
SELECT users.id, users.email, users.username 
FROM users 
WHERE users.email = ?
```

---

### ✅ Como Verificar Saúde do Banco

```bash
# FastAPI health check
curl http://localhost:8000/health

# Alembic status
alembic current
alembic history

# Psql (PostgreSQL)
psql -h localhost -U postgres -d surforecast_db -c "\dt"

# SQLite
sqlite3 surforecast_local.db ".tables"
```

---

### ✅ Como Reverter Migrações

```bash
# Voltar 1 migração
alembic downgrade -1

# Voltar para versão específica
alembic downgrade 41b81d64b016

# Voltar para estado inicial
alembic downgrade base
```

---

## 📞 Ainda Precisa de Ajuda?

1. **Verifique os logs**: `uvicorn app.main:app --log-level debug`
2. **Rodar testes**: `pytest -v --tb=short`
3. **Validar import**: `python -c "from app.main import app; print('OK')"`
4. **Verificar BD**: `alembic current; alembic history`

---

**Última atualização**: 29 de Outubro de 2025
