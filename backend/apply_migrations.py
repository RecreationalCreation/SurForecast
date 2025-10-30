#!/usr/bin/env python
"""Apply migrations to Supabase using psycopg (synchronous driver)."""

import sys
import os
import dotenv
import psycopg

# Load .env file
dotenv.load_dotenv()

def main():
    db_url = os.getenv("DATABASE_URL")
    
    if not db_url:
        print("❌ DATABASE_URL não encontrada no .env")
        return 1

    # Remove o prefixo postgresql+psycopg se existir
    db_url = db_url.replace("postgresql+psycopg://", "postgresql://")
    
    # Adicionar flags para evitar problemas de conectividade no Windows
    if "?" not in db_url:
        db_url += "?sslmode=require&gssencmode=disable"
    
    print(f"Conectando a: {db_url.split('@')[0]}@...")
    
    try:
        with psycopg.connect(db_url) as conn:
            print("✅ Conectado ao Supabase com sucesso!")
            
            # Ler o arquivo SQL
            with open("migrations_to_apply.sql") as f:
                sql = f.read()
            
            # Executar as migrations
            with conn.cursor() as cur:
                cur.execute(sql)
            
            conn.commit()
            print("✅ Migrations executadas com sucesso no Supabase!")
            return 0
            
    except Exception as e:
        print(f"❌ Erro ao aplicar migrations: {type(e).__name__}: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
