#!/usr/bin/env python
"""Simple test to verify Supabase tables exist."""

import os
import sys
import asyncio
import dotenv

# Load .env file
dotenv.load_dotenv()

# Windows asyncio fix
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

async def main():
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy import text
    
    db_url = os.getenv("DATABASE_URL")
    
    if not db_url:
        print("[ERRO] DATABASE_URL nao encontrada")
        return 1
    
    print("Conectando ao Supabase...")
    
    try:
        engine = create_async_engine(db_url, echo=False, pool_pre_ping=True)
        
        async with engine.connect() as connection:
            # Test 1: Simple query
            result = await connection.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"[OK] Conectado! PostgreSQL: {version[:50]}...")
            
            # Test 2: Check tables
            result = await connection.execute(text("""
                SELECT COUNT(*) FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            table_count = result.scalar()
            print(f"[OK] {table_count} tabelas encontradas")
            
            # Test 3: List key tables
            result = await connection.execute(text("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' 
                ORDER BY table_name
            """))
            tables = [row[0] for row in result.fetchall()]
            
            print("\nTabelas:")
            for table in tables:
                print(f"  - {table}")
            
            # Test 4: Check for required tables
            required = {'users', 'beaches', 'forecasts', 'user_profiles'}
            existing = set(tables)
            
            if required.issubset(existing):
                print("\n[OK] TUDO OK! Todas as tabelas necessarias existem!")
                return 0
            else:
                missing = required - existing
                print(f"\n[ERRO] Tabelas faltando: {missing}")
                return 1
        
        await engine.dispose()
        
    except Exception as e:
        print(f"[ERRO] {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
