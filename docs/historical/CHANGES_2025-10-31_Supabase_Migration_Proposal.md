# 🔄 CHANGES_2025-10-31_Supabase_Migration_Proposal

**Data:** 31 de outubro de 2025  
**Status:** 📋 **PROPOSTA - Aguardando Aprovação**  
**Autor:** GitHub Copilot  
**Versão Anterior:** 0.1.0  
**Versão Nova:** 0.2.0  

---

## 📋 Resumo Executivo

Este documento detalha a **proposta de migração** do projeto SurForecast backend de uma arquitetura com **SQLAlchemy ORM + PostgreSQL direto** para **Supabase + SDK Python**.

A mudança **não altera a lógica de negócio** (Services continuam iguais), mas **simplifica significativamente** a arquitetura removendo camadas desnecessárias (Repositories, Database management, Migrations com Alembic).

### ✅ Benefícios Esperados

| Aspecto | Antes | Depois | Ganho |
|---------|-------|--------|-------|
| **Linhas de código DB** | ~1500+ | ~800 | -47% |
| **Dependências DB** | 6 | 1 | -83% |
| **Gerenciamento de Pool** | Manual | Automático | Simpler |
| **Autenticação** | Manual | Built-in | Faster |
| **Tempo Deploy** | ~5min | ~2min | -60% |
| **Escalabilidade** | Limitada | Automática | Better |

---

## 🗂️ Alterações Propostas

### **1️⃣ Estrutura de Diretórios**

#### **Será MANTIDO:**
```
backend/
├── app/
│   ├── main.py                          ✅ Sem mudanças
│   ├── config.py                        ✅ Sem mudanças (adicionar SUPABASE_*)
│   ├── schemas/                         ✅ Sem mudanças
│   │   ├── forecastSchema.py
│   │   ├── beachOrientationSchema.py
│   │   └── personalizationSchema.py
│   ├── services/                        ✅ MANTÉM lógica, muda acesso a dados
│   │   ├── forecastService.py
│   │   ├── beachOrientationService.py
│   │   ├── personalizationService.py
│   │   └── supabase_client.py           ✨ NOVO
│   └── api/                             ✅ Endpoints sem mudança
│       ├── forecastApi.py
│       ├── beachOrientationApi.py
│       └── personalizationApi.py
│
├── migrations/                          ✅ MANTÉM para documentação
│   ├── schema.sql                       ✨ NOVO: snapshot do schema
│   ├── supabase_migrations/             ✨ NOVO: histórico de migrações
│   │   ├── 001_initial_schema.sql
│   │   ├── 002_add_personalization.sql
│   │   └── 003_add_chat_messages.sql
│   └── README.md                        ✨ NOVO: guia de migrações
│
├── models/
│   ├── base.py                          ❌ REMOVER (não é ORM)
│   ├── beach.py                         ❌ REMOVER (era SQLAlchemy)
│   ├── forecast.py                      ❌ REMOVER
│   ├── user.py                          ❌ REMOVER
│   ├── chat_message.py                  ❌ REMOVER
│   ├── saved_forecast.py                ❌ REMOVER
│   ├── user_profile.py                  ❌ REMOVER
│   ├── user_forecast_score.py           ❌ REMOVER
│   └── documentation.py                 ✨ NOVO: apenas para referência
│
├── repositories/                        ❌ REMOVER TUDO
│   ├── base.py
│   ├── beach.py
│   ├── forecast.py
│   ├── saved_forecast.py
│   └── user.py
│
├── database.py                          ❌ REMOVER
├── tests/
│   ├── test_supabase_mocking_examples.py  ✨ NOVO: exemplos de testes
│   ├── test_forecast_service.py           ⚠️ REQUER ATUALIZAÇÃO
│   ├── test_orientation_service.py        ⚠️ REQUER ATUALIZAÇÃO
│   └── conftest.py                        ⚠️ REQUER ATUALIZAÇÃO
│
├── scripts/
│   ├── dump_supabase_schema.py          ✨ NOVO: exportar schema
│   ├── reset_postgres_db.py             ❌ REMOVER (Supabase Dashboard)
│   ├── clean_database.py                ❌ REMOVER
│   └── clean_migration.py               ❌ REMOVER
│
├── pyproject.toml                       ⚠️ REQUER ATUALIZAÇÃO
│   └── Remover: sqlalchemy, alembic, psycopg2, asyncpg
│   └── Adicionar: supabase, gotrue
│
└── migrations/                          ❌ REMOVER
    └── alembic.ini
    └── env.py
    └── script.py.mako
```

---

### **2️⃣ Arquivos Criados**

#### **`backend/app/services/supabase_client.py`** (✨ NOVO)
- Wrapper abstrato sobre Supabase SDK
- Suporta modo MOCK para testes
- Implementa operações CRUD para:
  - Users
  - Beaches
  - Forecasts
  - User Preferences
  - Saved Forecasts
  - Chat Messages

**Por que:** Centralizar lógica de acesso a banco, facilitar mocking e mudanças futuras.

#### **`backend/app/models/documentation.py`** (✨ NOVO)
- Modelos Pydantic apenas para **documentação**
- IDE autocomplete e type hints
- **NÃO usa SQLAlchemy**
- Sincronizado com schema Supabase

**Por que:** Manter referência clara do schema sem adicionar dependências ORM.

#### **`backend/migrations/schema.sql`** (✨ NOVO)
- Snapshot do schema PostgreSQL atual
- Atualizado automaticamente via script
- Permite visualização clara da estrutura

**Por que:** Versionamento e documentação do schema.

#### **`backend/migrations/supabase_migrations/`** (✨ NOVO)
- Histórico sequencial de migrações
- Cada arquivo `.sql` com timestamp e descrição
- Permite reproduzir banco em outro ambiente

**Por que:** Rastreabilidade das mudanças, best practice de versionamento.

#### **`backend/scripts/dump_supabase_schema.py`** (✨ NOVO)
- Exporta schema atual do Supabase para `schema.sql`
- Suporta múltiplos métodos (CLI, SQL direto)
- Executar após mudanças no Supabase Dashboard

**Por que:** Manter documentação sincronizada com realidade.

#### **`backend/tests/test_supabase_mocking_examples.py`** (✨ NOVO)
- 5 estratégias diferentes de mockar Supabase
- Exemplos de fixtures pytest reutilizáveis
- Testes assincronos com mock

**Por que:** Guia prático para escrever testes sem conectar ao banco real.

#### **`backend/MIGRATION_GUIDE_PYPROJECT.md`** (✨ NOVO)
- Guia completo de atualização do `pyproject.toml`
- Dependências antes/depois
- Passo-a-passo de instalação

**Por que:** Documentação clara das mudanças de dependências.

---

### **3️⃣ Arquivos Removidos**

#### **`backend/app/database.py`** ❌
```python
# ANTES: Gerenciava pool de conexões PostgreSQL com SQLAlchemy
engine = create_async_engine(DATABASE_URL, poolclass=...)
async def init_db(): ...
async def get_session(): ...

# DEPOIS: Supabase cuida disso
supabase.auth.sign_in_with_password(...)
```

#### **`backend/app/repositories/`** ❌
```python
# ANTES: ForecastRepository, UserRepository, etc
class ForecastRepository(BaseRepository[Forecast]):
    async def get_latest_by_beach(self, beach_id): ...

# DEPOIS: Supabase SDK direto
supabase.table("forecasts").select().execute()
```

#### **`backend/app/models/` (modelos SQLAlchemy)** ❌
```python
# ANTES: SQLAlchemy ORM models
class Forecast(Base):
    __tablename__ = "forecasts"
    id: Mapped[int] = mapped_column(primary_key=True)

# DEPOIS: Apenas Pydantic schemas em documentation.py
class Forecast(BaseModel):
    id: int
    beach_id: int
```

#### **`backend/migrations/alembic.ini`** ❌
#### **`backend/migrations/env.py`** ❌
#### **`backend/migrations/script.py.mako`** ❌
- Alembic-specific, não mais necessário
- Supabase gerencia migrações via Dashboard ou CLI

#### **`backend/scripts/` (scripts DB)** ❌
- `reset_postgres_db.py` → usar Supabase Dashboard
- `clean_database.py` → não mais necessário
- `clean_migration.py` → não mais necessário

---

## 🔄 Impacto em Services

### **ForecastService**

**Antes:**
```python
from app.repositories.forecast import ForecastRepository
from sqlalchemy.ext.asyncio import AsyncSession

class ForecastService:
    def __init__(self, session: AsyncSession):
        self.repo = ForecastRepository(session)
    
    async def get_forecasts(self, beach_id):
        return await self.repo.get_latest_by_beach(beach_id)
```

**Depois:**
```python
from app.services.supabase_client import SupabaseClient

class ForecastService:
    def __init__(self, supabase: SupabaseClient):
        self.supabase = supabase
    
    async def get_forecasts(self, beach_id):
        return await self.supabase.get_forecasts(beach_id=beach_id)
```

**Diferença:** Menos camadas, mesma funcionalidade.

---

## 🧪 Impacto em Testes

### **Antes (com SQLAlchemy):**
```python
@pytest.fixture
async def db_session():
    async with create_async_engine(...) as engine:
        async with AsyncSession(engine) as session:
            yield session

@pytest.mark.asyncio
async def test_get_forecasts(db_session):
    repo = ForecastRepository(db_session)
    forecasts = await repo.get_latest_by_beach(1)
```

### **Depois (com Supabase Mock):**
```python
@pytest.fixture
def mock_supabase():
    return SupabaseClient(use_mock=True)

@pytest.mark.asyncio
async def test_get_forecasts(mock_supabase):
    forecasts = await mock_supabase.get_forecasts(beach_id=1)
```

**Benefício:** Testes mais rápidos, sem dependência de banco.

---

## 📚 Dependências - Antes e Depois

### **Remover:**
```toml
sqlalchemy==2.0.23
alembic==1.13.1
psycopg2-binary==2.9.9
asyncpg==0.30.0
aiosqlite==0.21.0
greenlet==3.0.2
```

### **Adicionar:**
```toml
supabase==2.4.2
gotrue==2.13.0
pytest-mock==3.12.0  # dev only
```

**Redução:** -6 dependências → +2 (+pytest-mock)

---

## ⚙️ Configuração

### **Novas Variáveis de Ambiente**

```bash
# .env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key  # Para admin operations
```

### **Atualizar `config.py`:**

```python
class Settings(BaseSettings):
    # Supabase
    supabase_url: str = Field(..., json_schema_extra={"env": "SUPABASE_URL"})
    supabase_key: str = Field(..., json_schema_extra={"env": "SUPABASE_KEY"})
    supabase_service_role_key: Optional[str] = Field(None)
    
    # Remover:
    # database_url: str = Field(...)
    # db_echo: bool = Field(...)
    # db_pool_size: int = Field(...)
```

---

## 🚀 Plano de Implementação

### **Fase 1: Preparação (Dia 1-2)**
- [ ] Criar branch `feature/supabase-migration`
- [ ] Revisar este documento com você
- [ ] Criar estrutura de migrações

### **Fase 2: Criação de Novos Arquivos (Dia 2-3)**
- [ ] Criar `supabase_client.py`
- [ ] Criar `models/documentation.py`
- [ ] Criar `scripts/dump_supabase_schema.py`
- [ ] Atualizar `pyproject.toml`

### **Fase 3: Refatoração de Services (Dia 3-4)**
- [ ] Atualizar `ForecastService`
- [ ] Atualizar `BeachOrientationService`
- [ ] Atualizar `PersonalizationService`
- [ ] Atualizar `main.py` (lifespan events)

### **Fase 4: Atualização de Testes (Dia 4-5)**
- [ ] Atualizar testes existentes
- [ ] Usar mocks Supabase
- [ ] Adicionar novos testes

### **Fase 5: Limpeza (Dia 5)**
- [ ] Remover repositórios
- [ ] Remover modelos SQLAlchemy
- [ ] Remover `database.py`
- [ ] Remover scripts antigos

### **Fase 6: Validação (Dia 5-6)**
- [ ] Rodar testes
- [ ] Testar endpoints
- [ ] Verificar Docker compose

---

## ⚠️ Pontos de Atenção

### **1. Transações**
- **Antes:** SQLAlchemy gerenciava automaticamente
- **Depois:** Supabase também gerencia
- **Ação:** Nenhuma - automático

### **2. Índices de Banco**
- **Antes:** Definidos em models.py
- **Depois:** Definidos em `schema.sql`
- **Ação:** Manter em documentação

### **3. Autenticação RLS (Row Level Security)**
- **Antes:** Não implementado
- **Depois:** Disponível no Supabase
- **Ação:** Implementar opcionalmente no futuro

### **4. Migração de Dados Existentes**
- **Se tem dados em PostgreSQL:** Usar Supabase data import
- **Se é novo:** Criar schema direto no Supabase

---

## ✅ Checklist de Aprovação

Antes de proceder com a implementação, confirme:

- [ ] Você concorda com remover Repositories
- [ ] Você concorda com remover SQLAlchemy models
- [ ] Você quer manter `models/documentation.py` para referência
- [ ] Você quer manter histórico de migrações em `migrations/supabase_migrations/`
- [ ] Você quer o script `dump_supabase_schema.py`
- [ ] Você quer exemplos de testes com mock em `test_supabase_mocking_examples.py`
- [ ] Python puro (sem TypeScript) é OK para você
- [ ] Você quer que eu proceed com a implementação

---

## 📞 Próximos Passos

1. **Você revisar** este documento
2. **Você me dizer** o que mudar/adicionar
3. **Debatermos** detalhes técnicos se necessário
4. **Você dar aprovação** explícita
5. **Eu implementar** as mudanças no código
6. **Você revisar** e fazer commit

---

## 📝 Notas

- Nenhuma mudança foi feita no código real ainda
- Isto é apenas uma PROPOSTA
- Todos os exemplos são apenas ilustrativos
- Aguardando sua aprovação antes de prosseguir

---

**Criado em:** 31 de outubro de 2025 às 00:00  
**Status:** 📋 PROPOSTA - Aguardando Review e Aprovação
