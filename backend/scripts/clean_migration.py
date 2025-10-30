"""
Script para remover uma migration específica do Alembic no PostgreSQL.

Útil para:
- Desfazer uma migration específica
- Corrigir migrations com erro
- Limpar histórico de migrations

Variáveis de ambiente esperadas:
- DATABASE_URL: PostgreSQL connection string
"""

import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from app.config import get_settings


async def remove_migration(migration_id: str):
    """
    Remove uma migration do histórico de alembic_version.
    
    Args:
        migration_id: ID da migration (ex: "9c2cb41c0581")
    """
    settings = get_settings()
    database_url = settings.database_url
    
    print(f"🔍 Procurando migration: {migration_id}")
    
    engine = create_async_engine(database_url, echo=False)
    
    try:
        async with engine.begin() as conn:
            # Verificar se migration existe
            result = await conn.execute(
                text("SELECT version_num FROM alembic_version WHERE version_num = :version"),
                {"version": migration_id}
            )
            existing = result.fetchone()
            
            if not existing:
                print(f"❌ Migration '{migration_id}' não encontrada no histórico")
                return False
            
            # Remover migration
            await conn.execute(
                text("DELETE FROM alembic_version WHERE version_num = :version"),
                {"version": migration_id}
            )
            
            print(f"✅ Migration '{migration_id}' removida do histórico!")
            print("💡 Próximo passo: Execute 'alembic downgrade' para desfazer as mudanças no schema")
            return True
            
    except Exception as e:
        print(f"❌ Erro ao remover migration: {e}")
        return False
    
    finally:
        await engine.dispose()


async def list_migrations():
    """Lista todas as migrations aplicadas."""
    settings = get_settings()
    database_url = settings.database_url
    
    engine = create_async_engine(database_url, echo=False)
    
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT version_num FROM alembic_version ORDER BY version_num"))
            migrations = result.fetchall()
            
            if not migrations:
                print("Nenhuma migration aplicada")
                return
            
            print("\n📋 Migrations aplicadas:")
            for migration in migrations:
                print(f"  - {migration[0]}")
    
    except Exception as e:
        print(f"❌ Erro ao listar migrations: {e}")
    
    finally:
        await engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python clean_migration.py <migration_id>")
        print("     python clean_migration.py --list")
        print("\nExemplo: python clean_migration.py 9c2cb41c0581")
        sys.exit(1)
    
    if sys.argv[1] == "--list":
        asyncio.run(list_migrations())
    else:
        success = asyncio.run(remove_migration(sys.argv[1]))
        sys.exit(0 if success else 1)
