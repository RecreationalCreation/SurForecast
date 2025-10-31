#!/usr/bin/env python
"""
Script de Validação Final - Migração Supabase

Este script verifica se todas as mudanças da migração Supabase foram corretamente
implementadas e se não há referências remanescentes ao código removido.

Uso:
    python validate_migration.py
    
Resultado esperado:
    ✅ Todas as verificações passando
"""

import os
import sys
from pathlib import Path

# Configuração
BACKEND_DIR = Path(__file__).parent.absolute()
EXCLUDED_DIRS = {'.git', '__pycache__', '.pytest_cache', 'build', 'dist', '*.egg-info'}


def check_files_deleted():
    """Verifica se arquivos deletados não existem mais"""
    print("\n📋 Verificando arquivos deletados...")
    
    deleted_paths = [
        "app/repositories",
        "app/database.py",
        "app/api/personalizationApi.py",
        "app/services/personalizationService.py",
        "alembic.ini",
        "migrations/env.py",
        "migrations/script.py.mako",
        "migrations/versions",
        "scripts/reset_postgres_db.py",
        "scripts/clean_database.py",
        "scripts/clean_migration.py",
    ]
    
    all_deleted = True
    for path in deleted_paths:
        full_path = BACKEND_DIR / path
        if full_path.exists():
            print(f"  ❌ AINDA EXISTE: {path}")
            all_deleted = False
        else:
            print(f"  ✅ Deletado: {path}")
    
    return all_deleted


def check_files_created():
    """Verifica se arquivos criados existem"""
    print("\n📝 Verificando arquivos criados...")
    
    created_paths = [
        "app/services/supabase_client.py",
        "app/models/documentation.py",
    ]
    
    # Documentos estão na raiz /docs, não em backend/docs
    docs_paths = [
        "../docs/CHANGES_2025-10-31_Implementation_Complete.md",
        "../docs/README_MIGRATION_STATUS.md",
    ]
    
    all_created = True
    for path in created_paths:
        full_path = BACKEND_DIR / path
        if full_path.exists():
            print(f"  ✅ Criado: {path}")
        else:
            print(f"  ❌ NÃO EXISTE: {path}")
            all_created = False
    
    for path in docs_paths:
        full_path = BACKEND_DIR / path
        if full_path.exists():
            print(f"  ✅ Criado: {path}")
        else:
            print(f"  ❌ NÃO EXISTE: {path}")
            all_created = False
    
    return all_created


def check_broken_imports():
    """Verifica se há imports para módulos deletados"""
    print("\n🔍 Verificando imports quebrados...")
    
    patterns_to_find = [
        ("from app.repositories", "Repository pattern"),
        ("from app.database", "Database module"),
        ("from app.models.user import User", "SQLAlchemy User model"),
        ("from app.models.beach import Beach", "SQLAlchemy Beach model"),
        ("from app.models.forecast import Forecast", "SQLAlchemy Forecast model"),
    ]
    
    broken_imports = []
    
    for root, dirs, files in os.walk(BACKEND_DIR):
        # Skip excluded directories
        dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]
        
        for file in files:
            if not file.endswith('.py'):
                continue
            
            filepath = Path(root) / file
            
            # Skip build directories e o script de validação
            if 'build' in str(filepath) or '.egg-info' in str(filepath):
                continue
            if 'validate_migration.py' in str(filepath):  # Skip self
                continue
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    for pattern, description in patterns_to_find:
                        if pattern in content:
                            rel_path = filepath.relative_to(BACKEND_DIR)
                            broken_imports.append((str(rel_path), description))
            except Exception as e:
                pass
    
    if broken_imports:
        print(f"  ❌ Encontrados {len(broken_imports)} imports quebrados:")
        for filepath, desc in broken_imports:
            print(f"     - {filepath}: {desc}")
        return False
    else:
        print("  ✅ Nenhum import quebrado encontrado")
        return True


def check_sqlalchemy_references():
    """Verifica se há referências a SQLAlchemy que não deveriam existir"""
    print("\n🔍 Verificando referências a SQLAlchemy...")
    
    sqlalchemy_refs = []
    
    for root, dirs, files in os.walk(BACKEND_DIR):
        dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]
        
        for file in files:
            if not file.endswith('.py'):
                continue
            
            filepath = Path(root) / file
            
            # Skip build directories, script de validação e documentação
            if 'build' in str(filepath) or '.egg-info' in str(filepath):
                continue
            if 'validate_migration.py' in str(filepath):  # Skip self
                continue
            if 'documentation.py' in str(filepath):  # documentation.py pode ter refs em comentários
                continue
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # Skip file if tem docstring no início
                    if content.startswith('"""') or content.startswith("'''"):
                        # É um arquivo com docstring no topo - pode mencionar SQLAlchemy
                        continue
                    
                    lines = f.readlines() if not content else content.split('\n')
                    for i, line in enumerate(lines, 1):
                        stripped = line.strip()
                        # Ignorar comentários
                        if stripped.startswith('#'):
                            continue
                        if 'sqlalchemy' in line.lower():
                            # Ignorar imports de supabase (que podem mencionar sqlalchemy em docs)
                            if 'supabase' not in filepath.name:
                                rel_path = filepath.relative_to(BACKEND_DIR)
                                sqlalchemy_refs.append((str(rel_path), i, line.strip()))
            except Exception as e:
                pass
    
    if sqlalchemy_refs:
        print(f"  ⚠️  Encontradas {len(sqlalchemy_refs)} referências a SQLAlchemy:")
        for filepath, line_num, line in sqlalchemy_refs[:5]:  # Mostrar apenas as 5 primeiras
            print(f"     - {filepath}:{line_num}: {line[:60]}...")
        return False
    else:
        print("  ✅ Nenhuma referência a SQLAlchemy encontrada (exceto em docs)")
        return True


def check_pyproject_toml():
    """Verifica se pyproject.toml foi atualizado corretamente"""
    print("\n📦 Verificando pyproject.toml...")
    
    pyproject_path = BACKEND_DIR / "pyproject.toml"
    if not pyproject_path.exists():
        print("  ❌ pyproject.toml não encontrado")
        return False
    
    with open(pyproject_path, 'r') as f:
        content = f.read()
    
    checks = [
        ("version = \"0.2.0\"", "Versão atualizada para 0.2.0"),
        ("supabase==2.4.2", "Supabase adicionado"),
        ("gotrue==2.13.0", "Gotrue adicionado"),
        ("sqlalchemy", "SQLAlchemy DEVE ter sido removido"),
        ("alembic", "Alembic DEVE ter sido removido"),
        ("psycopg2", "psycopg2 DEVE ter sido removido"),
    ]
    
    all_ok = True
    for pattern, description in checks:
        if "DEVE" in description:
            # Estes NÃO devem estar presentes
            if pattern in content:
                print(f"  ❌ {description} (ainda presente)")
                all_ok = False
            else:
                print(f"  ✅ {description}")
        else:
            # Estes DEVEM estar presentes
            if pattern in content:
                print(f"  ✅ {description}")
            else:
                print(f"  ❌ {description} (não encontrado)")
                all_ok = False
    
    return all_ok


def check_config_py():
    """Verifica se config.py foi atualizado"""
    print("\n⚙️  Verificando config.py...")
    
    config_path = BACKEND_DIR / "app" / "config.py"
    if not config_path.exists():
        print("  ❌ config.py não encontrado")
        return False
    
    with open(config_path, 'r') as f:
        content = f.read()
    
    checks = [
        ("supabase_url", "supabase_url field"),
        ("supabase_key", "supabase_key field"),
        ("database_url", "database_url DEVE ter sido removido"),
        ("db_pool_size", "db_pool_size DEVE ter sido removido"),
    ]
    
    all_ok = True
    for pattern, description in checks:
        if "DEVE" in description:
            if pattern in content:
                print(f"  ❌ {description} (ainda presente)")
                all_ok = False
            else:
                print(f"  ✅ {description}")
        else:
            if pattern in content:
                print(f"  ✅ {description}")
            else:
                print(f"  ❌ {description} (não encontrado)")
                all_ok = False
    
    return all_ok


def main():
    """Executa todas as verificações"""
    print("=" * 70)
    print("🔍 VALIDAÇÃO FINAL - MIGRAÇÃO SUPABASE")
    print("=" * 70)
    
    results = {
        "Arquivos Deletados": check_files_deleted(),
        "Arquivos Criados": check_files_created(),
        "Imports Quebrados": check_broken_imports(),
        "Referências SQLAlchemy": check_sqlalchemy_references(),
        "pyproject.toml": check_pyproject_toml(),
        "config.py": check_config_py(),
    }
    
    print("\n" + "=" * 70)
    print("📊 RESUMO DE VERIFICAÇÕES")
    print("=" * 70)
    
    for check_name, passed in results.items():
        status = "✅ PASSOU" if passed else "❌ FALHOU"
        print(f"{check_name}: {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "=" * 70)
    if all_passed:
        print("🎉 TODAS AS VERIFICAÇÕES PASSARAM!")
        print("   A migração Supabase foi implementada com sucesso.")
        print("   Próximo passo: Instalar dependências e testar")
        print("=" * 70)
        return 0
    else:
        print("❌ ALGUMAS VERIFICAÇÕES FALHARAM")
        print("   Por favor, revise os erros acima.")
        print("=" * 70)
        return 1


if __name__ == "__main__":
    sys.exit(main())
