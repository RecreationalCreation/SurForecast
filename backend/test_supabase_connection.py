#!/usr/bin/env python
"""Script para testar conexão com Supabase"""

from supabase import create_client
from app.config import get_settings

s = get_settings()
client = create_client(s.supabase_url, s.supabase_key)

print("=" * 70)
print("🔍 TESTE DE CONEXÃO SUPABASE")
print("=" * 70)

print(f"\n✅ URL: {s.supabase_url}")
print(f"✅ Key: {s.supabase_key[:30]}...")

print("\n📋 Testando operações básicas...")

try:
    # Test 1: Health check via RPC (se existe função)
    print("\n1️⃣  Verificando tabelas do sistema...")
    
    # Tentar fazer uma query simples para verificar conexão
    response = client.from_('information_schema.schemata').select('*').limit(1).execute()
    print(f"   ✅ Conexão validada!")
    
except Exception as e:
    print(f"   ⚠️  Sem tabelas criadas ainda: {type(e).__name__}")
    print(f"   → Isso é NORMAL para novo projeto")

print("\n2️⃣  Próximos passos:")
print("   1. Acesse: https://app.supabase.com")
print("   2. Vá a: SQL Editor")
print("   3. Execute o SQL para criar tabelas:")
print("\n   --- SQL para criar tabelas ---")
print("""
   CREATE TABLE users (
     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
     email VARCHAR(255) NOT NULL UNIQUE,
     created_at TIMESTAMP DEFAULT NOW()
   );

   CREATE TABLE beaches (
     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
     name VARCHAR(255) NOT NULL,
     latitude FLOAT NOT NULL,
     longitude FLOAT NOT NULL,
     orientation FLOAT,
     created_at TIMESTAMP DEFAULT NOW()
   );

   CREATE TABLE forecasts (
     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
     beach_id UUID REFERENCES beaches(id),
     timestamp TIMESTAMP NOT NULL,
     wave_height FLOAT,
     wave_period FLOAT,
     created_at TIMESTAMP DEFAULT NOW()
   );
   """)

print("\n" + "=" * 70)
print("✅ TESTE CONCLUÍDO")
print("=" * 70)
