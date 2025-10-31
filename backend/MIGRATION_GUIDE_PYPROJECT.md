"""
GUIA: Como atualizar pyproject.toml para Supabase

Este arquivo mostra as mudanças necessárias no seu pyproject.toml
após migrar de SQLAlchemy + PostgreSQL direto para Supabase.

ANTES: Dependências com SQLAlchemy
DEPOIS: Dependências com Supabase SDK
"""

# ============================================================================
# PYPROJECT.TOML ANTES (SQLAlchemy + Alembic)
# ============================================================================

"""
[project]
name = "surforecast-backend"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
  "fastapi==0.115.2",
  "uvicorn[standard]==0.32.0",
  "httpx==0.27.2",
  "python-dotenv==1.0.1",
  "pydantic==2.9.2",
  "pydantic-settings==2.2.1",
  "numpy==1.25.2",
  "shapely==2.0.1",
  "pyproj==3.6.0",
  "sqlalchemy==2.0.23",              # ❌ REMOVER
  "alembic==1.13.1",                 # ❌ REMOVER
  "psycopg2-binary==2.9.9",          # ❌ REMOVER
  "asyncpg==0.30.0",                 # ❌ REMOVER
  "aiosqlite==0.21.0",               # ❌ REMOVER
  "greenlet==3.0.2",                 # ❌ REMOVER
]
"""

# ============================================================================
# PYPROJECT.TOML DEPOIS (Supabase)
# ============================================================================

"""
[project]
name = "surforecast-backend"
version = "0.1.0"
description = "SurfForecast backend (FastAPI + Supabase)"
readme = "README.md"
authors = [ { name = "pcp2003" } ]
requires-python = ">=3.11"

dependencies = [
  # FastAPI & Web
  "fastapi==0.115.2",
  "uvicorn[standard]==0.32.0",
  "httpx==0.27.2",
  
  # Configuration & Environment
  "python-dotenv==1.0.1",
  "pydantic==2.9.2",
  "pydantic-settings==2.2.1",
  
  # Data Science & Geolocation
  "numpy==1.25.2",
  "shapely==2.0.1",
  "pyproj==3.6.0",
  
  # Supabase (✨ NOVO ✨)
  "supabase==2.4.2",
  "gotrue==2.13.0",                   # Para autenticação Supabase
  
  # Optional: async supabase
  # "supabase[async]==2.4.2",
]

[project.optional-dependencies]
dev = [
  "pytest==8.3.3",
  "pytest-asyncio==0.22.0",
  "pytest-mock==3.12.0",              # ✨ NOVO (para mockar)
  "httpx==0.27.2",
  # Opcional: para migrations
  # "supabase-cli==1.0.0",
]

[build-system]
requires = ["setuptools>=61", "wheel"]
build-backend = "setuptools.build_meta"

[tool.pytest.ini_options]
pythonpath = "."
addopts = "-q"
"""

# ============================================================================
# PASSO-A-PASSO PARA ATUALIZAR
# ============================================================================

"""
1. Remover dependências SQLAlchemy:
   - sqlalchemy
   - alembic
   - psycopg2-binary
   - asyncpg
   - aiosqlite
   - greenlet

2. Adicionar Supabase:
   - supabase
   - gotrue (para auth)

3. Adicionar dev dependencies:
   - pytest-mock

4. Atualizar versão:
   version = "0.2.0"  (mudança significativa)

5. Atualizar descrição:
   description = "SurfForecast backend (FastAPI + Supabase)"

6. Executar:
   pip install -e .
   pip install -e ".[dev]"
"""

# ============================================================================
# EXEMPLO DE PYPROJECT.TOML COMPLETO E ATUALIZADO
# ============================================================================

complete_pyproject = """
[project]
name = "surforecast-backend"
version = "0.2.0"
description = "SurfForecast backend - Global deterministic surf forecasting (FastAPI + Supabase)"
readme = "README.md"
license = {text = "MIT"}
authors = [
    {name = "pcp2003", email = "your-email@example.com"}
]
requires-python = ">=3.11"
classifiers = [
    "Development Status :: 3 - Alpha",
    "Environment :: Web Environment",
    "Framework :: FastAPI",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3.11",
    "Topic :: Internet :: WWW/HTTP",
]

dependencies = [
    # Web Framework
    "fastapi==0.115.2",
    "uvicorn[standard]==0.32.0",
    "httpx==0.27.2",
    
    # Configuration & Validation
    "python-dotenv==1.0.1",
    "pydantic==2.9.2",
    "pydantic-settings==2.2.1",
    
    # Data Science & Geographic Processing
    "numpy==1.25.2",
    "shapely==2.0.1",
    "pyproj==3.6.0",
    
    # Database & API (Supabase)
    "supabase==2.4.2",
    "gotrue==2.13.0",
]

[project.optional-dependencies]
dev = [
    # Testing
    "pytest==8.3.3",
    "pytest-asyncio==0.22.0",
    "pytest-mock==3.12.0",
    "httpx==0.27.2",
    
    # Code Quality (optional)
    "black==24.1.0",
    "flake8==7.0.0",
    "mypy==1.7.0",
    
    # Database Migrations (optional)
    # "supabase-cli==1.0.0",
]

[build-system]
requires = ["setuptools>=61", "wheel"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["."]
include = ["app*"]
exclude = ["migrations*", "tests*", "scripts*", "build*"]

[tool.pytest.ini_options]
pythonpath = "."
addopts = "-q -v"
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.black]
line-length = 100
target-version = ["py311"]
include = '\.pyi?$'

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
"""

# ============================================================================
# COMANDOS PARA EXECUTAR APÓS ATUALIZAR
# ============================================================================

"""
# 1. Remover instalação antiga
pip uninstall -y surforecast-backend

# 2. Instalar dependências novas
cd backend
pip install -e .
pip install -e ".[dev]"

# 3. Verificar instalação
pip show supabase
pip show gotrue

# 4. Testar importação
python -c "from supabase import create_client; print('✅ Supabase importado')"

# 5. Rodar testes
pytest tests/

# 6. Iniciar servidor
uvicorn app.main:app --reload
"""
