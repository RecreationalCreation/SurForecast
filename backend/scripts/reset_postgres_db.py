"""
Script para resetar o banco de dados PostgreSQL durante desenvolvimento.

Útil para:
- Limpar dados de teste
- Recriar schema do zero
- Reverter migrations e recriá-las

Variáveis de ambiente esperadas:
- DATABASE_URL: PostgreSQL connection string (padrão: usar config.py)
"""

import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine
from app.database import Base
from app.config import get_settings


async def reset_database():
    """
    Reseta o banco de dados:
    1. Droppa todas as tabelas
    2. Recria todas as tabelas
    """
    settings = get_settings()
    database_url = settings.database_url
    
    print(f"🔄 Conectando ao PostgreSQL...")
    
    engine = create_async_engine(
        database_url,
        echo=False,
    )
    
    try:
        async with engine.begin() as conn:
            print("⚠️  Deletando todas as tabelas...")
            await conn.run_sync(Base.metadata.drop_all)
            print("✅ Tabelas deletadas!")
            
            print("🔨 Recriando todas as tabelas...")
            await conn.run_sync(Base.metadata.create_all)
            print("✅ Tabelas criadas!")
        
        print("\n✨ Banco de dados resetado com sucesso!")
        print("💡 Próximo passo: Execute 'alembic upgrade head' para aplicar migrations")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao resetar banco de dados: {e}")
        return False
    
    finally:
        await engine.dispose()


if __name__ == "__main__":
    success = asyncio.run(reset_database())
    sys.exit(0 if success else 1)
