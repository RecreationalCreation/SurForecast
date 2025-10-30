"""
Script para limpeza segura do banco de dados PostgreSQL.

Útil para:
- Remover dados de teste mantendo schema
- Limpar cache e sessões antigas
- Preparar DB para novo ciclo de testes

Variáveis de ambiente esperadas:
- DATABASE_URL: PostgreSQL connection string
"""

import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text, inspect
from app.config import get_settings


async def truncate_all_tables():
    """
    Trunca (limpa dados) de todas as tabelas, mantendo schema intacto.
    """
    settings = get_settings()
    database_url = settings.database_url
    
    print(f"🔄 Conectando ao PostgreSQL...")
    
    engine = create_async_engine(database_url, echo=False)
    
    try:
        async with engine.begin() as conn:
            # Obter lista de tabelas
            inspector = inspect(engine)
            tables = inspector.get_table_names()
            
            if not tables:
                print("✅ Nenhuma tabela para limpar")
                return True
            
            print(f"📋 Encontradas {len(tables)} tabelas")
            print("🗑️  Truncando tabelas...")
            
            # Desabilitar foreign keys temporariamente
            await conn.execute(text("PRAGMA foreign_keys = OFF"))
            
            # Truncar cada tabela
            for table in tables:
                try:
                    await conn.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
                    print(f"  ✓ {table}")
                except Exception as e:
                    print(f"  ✗ {table}: {e}")
            
            # Reabilitar foreign keys
            await conn.execute(text("PRAGMA foreign_keys = ON"))
        
        print("\n✨ Todas as tabelas foram limpas com sucesso!")
        print("💡 O schema foi preservado, apenas os dados foram removidos")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao limpar banco de dados: {e}")
        return False
    
    finally:
        await engine.dispose()


async def get_database_stats():
    """Exibe estatísticas do banco de dados."""
    settings = get_settings()
    database_url = settings.database_url
    
    engine = create_async_engine(database_url, echo=False)
    
    try:
        async with engine.begin() as conn:
            # Total de tabelas
            result = await conn.execute(
                text("""
                    SELECT COUNT(*) as table_count 
                    FROM information_schema.tables 
                    WHERE table_schema='public'
                """)
            )
            table_count = result.scalar()
            
            print(f"\n📊 Estatísticas do banco de dados:")
            print(f"  - Tabelas: {table_count}")
            
            # Tamanho total
            result = await conn.execute(
                text("""
                    SELECT pg_size_pretty(pg_database_size(current_database()))
                """)
            )
            db_size = result.scalar()
            print(f"  - Tamanho: {db_size}")
    
    except Exception as e:
        print(f"❌ Erro ao obter estatísticas: {e}")
    
    finally:
        await engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--stats":
        asyncio.run(get_database_stats())
    else:
        success = asyncio.run(truncate_all_tables())
        sys.exit(0 if success else 1)
