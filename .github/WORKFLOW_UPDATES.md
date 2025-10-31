# 🔄 GitHub Actions Workflow - Atualizado para Supabase

**Data:** 31 de outubro de 2025  
**Status:** ✅ Atualizado para v0.2.0  
**Arquivo:** `.github/workflows/backend-tests.yml`

---

## 📋 Resumo de Mudanças

### ✨ O Que Mudou

| Aspecto | Antes (v0.1.0) | Depois (v0.2.0) |
|--------|--------|---------|
| **Nome** | Backend tests | Backend Tests (Supabase + SDK) |
| **Python Versions** | 3.11 | 3.11, 3.12 |
| **Database** | PostgreSQL local + SQLAlchemy | Supabase mock mode |
| **Dependencies** | `".[dev]"` | `".[dev]"` + pytest-cov |
| **Env Vars** | STORMGLASS_API_KEY="" | SUPABASE_URL/KEY mock + LOG_LEVEL |
| **Tests** | pytest -q | pytest -v com coverage |
| **Coverage** | Não | Sim! Codecov integration |
| **Linting** | Não | Sim! flake8 (opcional) |

---

## 🚀 Principais Mudanças

### 1️⃣ **Nome Descritivo**
```yaml
# Antes
name: Backend tests

# Depois
name: Backend Tests (Supabase + SDK)
```

### 2️⃣ **Variáveis de Ambiente (Supabase)**
```yaml
# Novo: Mock credentials para CI
SUPABASE_URL: "https://mock.supabase.co"
SUPABASE_KEY: "mock-key-for-ci-tests"

# Mantido: API externa
STORMGLASS_API_KEY: "mock-api-key"

# Novo: Logging config
LOG_LEVEL: "INFO"
DEBUG: "false"
```

### 3️⃣ **Estratégia Multi-versão**
```yaml
# Antes
python-version: ['3.11']

# Depois
python-version: ['3.11', '3.12']
```

### 4️⃣ **Cache Explícito**
```yaml
# Novo: Apontar para pyproject.toml
cache-dependency-path: 'backend/pyproject.toml'
```

### 5️⃣ **Dependências Mais Completas**
```bash
# Novo: Garantir pytest-cov para cobertura
pip install --upgrade pytest pytest-asyncio pytest-cov
```

### 6️⃣ **Linting Automático** (novo!)
```yaml
- name: Lint with flake8 (optional)
  # Verifica sintaxe e problemas óbvios
  # Continue sem falhar
```

### 7️⃣ **Cobertura de Testes** (novo!)
```yaml
- name: Run unit tests with pytest
  # pytest -v --cov=app --cov-report=term-missing
  # Gera relatório de cobertura

- name: Upload coverage to Codecov
  # Integração com Codecov para tracking
```

### 8️⃣ **Relatório Resumido** (novo!)
```yaml
- name: Test output summary
  # Exibe informações claras ao final
```

---

## 🔍 Detalhes de Cada Etapa

### Checkout
```yaml
- name: Checkout code
  uses: actions/checkout@v4
```
✅ Pega o código do repositório

### Setup Python
```yaml
- name: Set up Python ${{ matrix.python-version }}
  cache-dependency-path: 'backend/pyproject.toml'
```
✅ Instala Python  
✅ Cache de pip baseado em `pyproject.toml`

### Instalar Dependências
```yaml
pip install ".[dev]"
pip install --upgrade pytest pytest-asyncio pytest-cov
```
✅ Instala pacote em modo dev  
✅ Instala ferramentas de teste e cobertura

### Linting (Novo!)
```yaml
flake8 app --count --select=E9,F63,F7,F82
```
✅ Verifica erros de sintaxe e undefined names  
✅ `continue-on-error: true` = não quebra o build

### Testes com Cobertura (Novo!)
```yaml
pytest tests/ -v --tb=short --cov=app --cov-report=term-missing
```
✅ Executa testes com output verboso  
✅ Gera relatório de cobertura  
✅ Mostra quais linhas não estão cobertas

### Gerar Relatório HTML
```yaml
pytest tests/ --cov=app --cov-report=html
```
✅ Cria `backend/htmlcov/index.html` com cobertura visual

### Upload Codecov (Novo!)
```yaml
- name: Upload coverage to Codecov
  uses: codecov/codecov-action@v3
```
✅ Integra com Codecov.io  
✅ Rastreia cobertura ao longo do tempo  
✅ Mostra badge de cobertura no README

### Resumo Final
```yaml
- name: Test output summary
  if: always()
```
✅ Sempre executa (mesmo se testes falharem)  
✅ Exibe informações formatadas

---

## 📊 Como Funciona a Integração Supabase

### Mock Mode em CI
```
CI → Testes rodam com:
  └─ SUPABASE_URL="https://mock.supabase.co"
  └─ SUPABASE_KEY="mock-key-for-ci-tests"
     └─ SupabaseClient detecta mock mode
        └─ Usa dados fake (gerados)
           └─ ✅ Testes passam sem banco real!
```

### Por Quê Mock?
- ✅ Testes rápidos (não conecta à internet)
- ✅ Sem dependência de Supabase estar online
- ✅ Sem custos (não usa banco real)
- ✅ Reproduzível e determinístico
- ✅ CI isolation (sem efeitos colaterais)

---

## 🧪 Testes Que Rodam

```
✅ test_forecast_service.py (11 testes)
✅ test_orientation_service.py (7 testes)
✅ test_supabase_mocking_examples.py (8 testes)
────────────────────────────────────────
✅ TOTAL: 26/26 testes
```

**Tempo estimado:** ~5-10 segundos em CI

---

## 📈 Cobertura de Código

### Antes
```
Sem cobertura automática
```

### Depois
```
pytest --cov=app --cov-report=html
├─ Relatório em: backend/htmlcov/index.html
├─ Integração Codecov no GitHub
└─ Badge de cobertura no README
```

### Exemplo de Badge
```markdown
[![codecov](https://codecov.io/gh/pcp2003/SurForecast/branch/databaseRoughFirstImplementation/graph/badge.svg)](https://codecov.io/gh/pcp2003/SurForecast)
```

---

## 🚀 Como Usar

### Localmente (mesmo que CI)
```bash
cd backend

# Instalar deps
pip install ".[dev]"

# Rodar testes
pytest tests/ -v --cov=app --cov-report=html

# Ver cobertura
open htmlcov/index.html  # macOS
start htmlcov/index.html  # Windows
xdg-open htmlcov/index.html  # Linux
```

### No GitHub
1. Push para branch
2. Workflow roda automaticamente
3. Vê resultado em: **Actions** tab no GitHub

---

## 📝 Próximas Ações (Opcional)

### Adicionar Badge de Cobertura
```markdown
# Em README.md
[![codecov](https://codecov.io/gh/pcp2003/SurForecast/branch/databaseRoughFirstImplementation/graph/badge.svg)](https://codecov.io/gh/pcp2003/SurForecast)
[![Tests](https://github.com/pcp2003/SurForecast/actions/workflows/backend-tests.yml/badge.svg)](https://github.com/pcp2003/SurForecast/actions/workflows/backend-tests.yml)
```

### Configurar Codecov (Opcional)
1. Acesse: https://codecov.io
2. Conecte GitHub
3. Selecione repositório
4. Ative

### Adicionar Status Check (Optional)
```yaml
# Exigir que testes passem antes de merge
Settings → Branches → Require status checks to pass
```

---

## 🔐 Segurança em CI

### ✅ Safe Defaults
- Credenciais Supabase são **mock** (não reais)
- API keys são **vazias/mock** (não chamam APIs)
- Variáveis sensíveis **não estão no código**
- Testes são **isolados** (sem side effects)

### ⚠️ Nunca Comitar
```bash
# ❌ Não comitar isto
SUPABASE_KEY=eyJhbGc...  # Chave real

# ✅ Usar secrets do GitHub se necessário
```

---

## ✅ Checklist

- [x] Workflow atualizado para Supabase
- [x] Mock credentials configuradas
- [x] Python 3.11 e 3.12 testadas
- [x] Coverage integrado
- [x] Linting opcional
- [x] Codecov ready
- [x] Documentado

---

## 📚 Referências

- **GitHub Actions Docs:** https://docs.github.com/en/actions
- **pytest-cov:** https://pytest-cov.readthedocs.io
- **Codecov:** https://codecov.io
- **flake8:** https://flake8.pycqa.org

---

**Workflow atualizado:** 31 de outubro de 2025  
**Versão:** 0.2.0 (Supabase)  
**Status:** ✅ Pronto para usar
