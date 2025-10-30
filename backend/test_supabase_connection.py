#!/usr/bin/env python
"""Test connection to Supabase database."""

import os
import sys
import asyncio
import dotenv

# Load .env file
dotenv.load_dotenv()

# Windows asyncio fix
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

async def test_connection():
    """Test async connection to Supabase."""
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy import text
    
    db_url = os.getenv("DATABASE_URL")
    
    if not db_url:
        print("[ERRO] DATABASE_URL nao encontrada no .env")
        return False
    
    print("[INFO] Testando conexao com Supabase...")
    print(f"   URL: {db_url.split('@')[0]}@...")
    
    try:
        # Create async engine
        engine = create_async_engine(
            db_url,
            echo=False,
            pool_size=2,
            max_overflow=2,
            pool_recycle=300,
            pool_pre_ping=True,
        )
        
        # Try to connect
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT 1"))
            print("[OK] Conexao bem-sucedida com Supabase!")
            
        await engine.dispose()
        return True
        
    except Exception as e:
        print(f"[ERRO] Erro ao conectar: {type(e).__name__}")
        print(f"   Detalhes: {e}")
        return False

async def test_database_schema():
    """Test if all tables exist."""
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy import inspect, text
    
    db_url = os.getenv("DATABASE_URL")
    
    print("\n[INFO] Verificando schema do banco...")
    
    try:
        engine = create_async_engine(db_url, echo=False, pool_pre_ping=True)
        
        async with engine.connect() as connection:
            # Get all tables
            result = await connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """))
            
            tables = [row[0] for row in result.fetchall()]
            
            required_tables = [
                'alembic_version',
                'beaches',
                'chat_messages',
                'favorite_beaches',
                'forecasts',
                'saved_forecasts',
                'user_forecast_scores',
                'user_profiles',
                'users',
            ]
            
            print(f"\n[INFO] Tabelas encontradas no banco:")
            for table in sorted(tables):
                status = "[OK]" if table in required_tables else "[INFO]"
                print(f"   {status} {table}")
            
            missing = set(required_tables) - set(tables)
            if missing:
                print(f"\n[ERRO] Tabelas faltando: {', '.join(missing)}")
                return False
            else:
                print(f"\n[OK] Todas as tabelas obrigatorias estao presentes!")
                return True
        
        await engine.dispose()
        
    except Exception as e:
        print(f"[ERRO] Erro ao verificar schema: {type(e).__name__}: {e}")
        return False

async def main():
    """Run all tests."""
    print("=" * 60)
    print("[TESTE] CONEXAO SUPABASE - SURFORECAST")
    print("=" * 60)
    
    # Test 1: Connection
    connection_ok = await test_connection()
    
    if not connection_ok:
        print("\n[ERRO] Nao foi possivel conectar ao Supabase!")
        print("   Verifique:")
        print("   1. Se o DATABASE_URL esta correto no .env")
        print("   2. Se voce tem acesso a internet")
        print("   3. Se o Supabase esta online")
        return 1
    
    # Test 2: Schema
    schema_ok = await test_database_schema()
    
    if not schema_ok:
        print("\n[ERRO] Schema do banco nao esta correto!")
        print("   Verifique se as migrations foram aplicadas no Supabase")
        return 1
    
    print("\n" + "=" * 60)
    print("[OK] TUDO OK! Backend esta pronto para usar Supabase!")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
