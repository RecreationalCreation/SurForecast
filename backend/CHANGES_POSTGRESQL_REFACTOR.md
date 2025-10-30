# 🎯 Refatoração: PostgreSQL Only Backend

**Data:** 30 de outubro de 2025  
**Objetivo:** Remover suporte a SQLite e usar exclusivamente PostgreSQL desde o início do desenvolvimento

---

## 📋 Resumo das Mudanças

Este documento descreve todas as alterações realizadas para remover SQLite e usar **apenas PostgreSQL** em todo o projeto SurForecast Backend.

### ✅ O que foi alterado:

1. **`app/database.py`** - Removido suporte condicional a SQLite
2. **`tests/conftest.py`** - Atualizado fixture para usar PostgreSQL em testes
3. **`scripts/`** - Removidos 3 scripts SQLite obsoletos, adicionados 3 scripts PostgreSQL novos
4. **`init-db.sh`** - Arquivo desnecessário (pode ser removido/movido)

### ❌ O que foi removido:

| Arquivo | Motivo |
|---------|--------|
| `scripts/clean_alembic.py` | Usa SQLite (`app.db`), não compatível com PostgreSQL |
| `scripts/reset_db.py` | Usa SQLite, projeto usa PostgreSQL via Docker |
| `scripts/full_reset.py` | Usa SQLite, desnecessário em ambiente Docker |

### ✅ O que foi adicionado:

| Arquivo | Descrição |
|---------|-----------|
| `scripts/reset_postgres_db.py` | Reseta completamente banco PostgreSQL (drop + create tables) |
| `scripts/clean_database.py` | Limpa dados mantendo schema, mostra estatísticas |
| `scripts/clean_migration.py` | Gerencia migrations: lista, remove, limpa histórico |
| `scripts/README.md` | Documentação de uso dos scripts |

---

## 🔧 Detalhes das Alterações

### 1. `app/database.py`

**Antes (Suporte Dual):**
```python
if "sqlite" in database_url:
    _engine = create_async_engine(
        database_url,
        echo=settings.db_echo,
        poolclass=NullPool,  # SQLite não usa pool
    )
else:
    _engine = create_async_engine(
        database_url,
        echo=settings.db_echo,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_recycle=settings.db_pool_recycle,
        pool_pre_ping=True,
    )
```

**Depois (PostgreSQL Only):**
```python
_engine = create_async_engine(
    database_url,
    echo=settings.db_echo,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_recycle=settings.db_pool_recycle,
    pool_pre_ping=True,  # Test connections before using
)
```

**Benefícios:**
- ✅ Código mais limpo e menos branches
- ✅ Connection pooling sempre ativado
- ✅ Melhor performance em produção
- ✅ Pool recycling reduz timeouts

### 2. `tests/conftest.py`

**Antes (SQLite em memória):**
```python
@pytest.fixture
async def async_db_session():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",  # ← SQLite em memória
        echo=False,
        future=True,
    )
    # ... rest of setup
```

**Depois (PostgreSQL do Docker):**
```python
@pytest.fixture
async def async_db_session():
    # Usar variáveis de ambiente para testes
    test_database_url = f"postgresql+asyncpg://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    
    engine = create_async_engine(
        test_database_url,
        echo=False,
        future=True,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
    )
    # ... rest of setup
```

**Benefícios:**
- ✅ Testes usam mesmo BD que produção
- ✅ Detecta bugs específicos do PostgreSQL
- ✅ Melhor fidelidade aos testes
- ✅ Pool e connection settings realistas

### 3. Scripts Adicionados

#### `reset_postgres_db.py`
```bash
python scripts/reset_postgres_db.py
```
- Deleta todas as tabelas
- Recria schema do zero
- Ideal para reset completo durante desenvolvimento

#### `clean_database.py`
```bash
# Limpar dados
python scripts/clean_database.py

# Ver estatísticas
python scripts/clean_database.py --stats
```
- Trunca todas as tabelas
- Remove dados mas mantém schema
- Mostra tamanho e estatísticas do DB

#### `clean_migration.py`
```bash
# Listar migrations
python scripts/clean_migration.py --list

# Remover uma migration específica
python scripts/clean_migration.py 9c2cb41c0581
```
- Gerencia histórico de migrations
- Remove entries do `alembic_version`
- Útil para desfazer migrations com erro

---

## 🌍 Novo Fluxo de Desenvolvimento

### 1️⃣ Setup Inicial

```bash
# Clone e entre no diretório
cd backend

# Configure variáveis de ambiente
cp .env.example .env  # Se existir, ou configure manualmente

# Inicie Docker Compose
docker-compose up -d

# Aguarde PostgreSQL ficar pronto
# O container backend executará automaticamente:
#   alembic upgrade head  (aplicar migrations)
#   uvicorn ...           (iniciar servidor)
```

### 2️⃣ Durante Desenvolvimento

```bash
# Faça mudanças no código e modelos

# Crie uma nova migration
alembic revision --autogenerate -m "Descrição da mudança"

# Revise a migration criada em migrations/versions/

# Aplique a migration
alembic upgrade head

# Teste as mudanças
pytest tests/ -v

# Se precisar reverter
alembic downgrade -1
```

### 3️⃣ Limpeza de Dados

```bash
# Limpar apenas dados (manter schema)
python scripts/clean_database.py

# Ver tamanho do banco
python scripts/clean_database.py --stats

# Reset completo (drop + create)
python scripts/reset_postgres_db.py
# Depois: alembic upgrade head
```

### 4️⃣ Testes

```bash
# Rodar todos os testes
pytest tests/ -v

# O pytest usando conftest.py com PostgreSQL:
# - Cria schema de teste
# - Roda cada teste
# - Deleta schema após cada teste
# - Garante isolamento total entre testes
```

---

## 📊 Visualizar Dados no PostgreSQL

### Opção 1: DBeaver (Recomendado - GUI)

```
1. Download: https://dbeaver.io/download/
2. Instale e abra
3. Conexão → Novo → PostgreSQL
4. Preencha:
   - Host: localhost
   - Port: 5432
   - Database: surforecast_db
   - Username: surforecast
   - Password: surforecast_dev
5. Teste conexão → Finish
6. Navegue pelas tabelas e dados
```

### Opção 2: pgAdmin (Web GUI)

```
1. Abra seu navegador
2. Vá para: http://localhost:5050
   - Email: admin@admin.com
   - Password: admin
3. Add new server:
   - Host: postgres (nome do container)
   - Port: 5432
   - Username: surforecast
   - Password: surforecast_dev
4. Explore as tabelas
```

### Opção 3: psql (CLI)

```bash
# Conectar ao banco de dados
psql -h localhost -U surforecast -d surforecast_db

# Comandos úteis:
\dt                          # Listar tabelas
\d <table_name>              # Ver estrutura de tabela
SELECT * FROM <table_name>;  # Ver dados
\l                           # Listar bancos
\q                           # Sair
```

### Opção 4: VS Code Extension

```
1. Instale: "SQL Tools" (mtxr.sqltools)
2. Instale o driver: "SQLTools PostgreSQL/Redshift Driver"
3. Clique no ícone SQL Tools na sidebar
4. Clique "Add New Connection"
5. Preencha os dados:
   - Server: localhost:5432
   - Database: surforecast_db
   - Username: surforecast
   - Password: surforecast_dev
6. Teste e salve
7. Clique em "Connect" e explore
```

---

## 🔍 Exemplos de Queries Úteis

### Ver todas as tabelas e suas definições
```sql
SELECT * FROM information_schema.tables 
WHERE table_schema = 'public';

-- Ver coluna específica
\d users
\d beaches
\d forecasts
```

### Contar registros por tabela
```sql
SELECT 
    schemaname,
    tablename,
    (SELECT count(*) FROM public.users) AS users_count,
    (SELECT count(*) FROM public.beaches) AS beaches_count,
    (SELECT count(*) FROM public.forecasts) AS forecasts_count;
```

### Ver última migration aplicada
```sql
SELECT * FROM alembic_version ORDER BY version_num DESC LIMIT 1;
```

### Ver tamanho do banco
```sql
SELECT pg_size_pretty(pg_database_size(current_database()));
```

### Deletar toda informação de uma tabela
```sql
TRUNCATE TABLE <table_name> CASCADE;
```

---

## ⚠️ Cuidados Importantes

### NÃO Recomendado em Produção:
- ❌ Usar `reset_postgres_db.py` em produção
- ❌ Usar `clean_database.py` em produção
- ❌ Modificar migrations já aplicadas
- ❌ Usar `alembic downgrade` em produção sem backup

### ✅ Procedimentos Seguros:
- ✅ Sempre fazer backup antes de migrations em prod
- ✅ Testar migrations em desenvolvimento primeiro
- ✅ Usar `alembic upgrade head` para aplicar
- ✅ Monitorar logs do Alembic

---

## 🚀 Benefícios da Refatoração

| Benefício | Impacto |
|-----------|---------|
| **Menos Código** | Removed SQLite branching logic, simpler codebase |
| **Melhor Fidelidade** | Testes usam PostgreSQL como produção |
| **Performance** | Connection pooling sempre ativo |
| **Confiabilidade** | Sem surpresas de compatibilidade |
| **Manutenção** | Um BD para gerenciar, não dois |
| **Deploy Simplificado** | Mesmas ferramentas dev → prod |

---

## 📚 Referências

- [SQLAlchemy AsyncIO](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [PostgreSQL Connection Pooling](https://www.postgresql.org/docs/current/sql-createtable.html)
- [DBeaver Download](https://dbeaver.io/download/)
- [pgAdmin Documentation](https://www.pgadmin.org/docs/)

---

## ✨ Próximos Passos Recomendados

1. ✅ Testar o projeto com `pytest tests/ -v`
2. ✅ Verificar que Docker Compose inicia sem erros
3. ✅ Explorar dados no PostgreSQL com DBeaver
4. ✅ Documentar em README do projeto
5. ✅ Atualizar CI/CD se houver (GitHub Actions, etc)

---

**Documentação preparada pelo GitHub Copilot**  
Seguindo as diretrizes em `.github/copilot-instructions.md`
