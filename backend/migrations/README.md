# SurForecast Database Migrations# 📊 Migrations - Supabase PostgreSQL



**Version:** 2.0  Este diretório contém o schema e histórico de migrações do banco de dados Supabase.

**Date:** 31 de outubro de 2025  

**Status:** ✅ Ready for fresh database setup## 📁 Estrutura



---```

migrations/

## 📁 Estrutura├── schema.sql                  # Snapshot atual do schema (gerado automaticamente)

├── supabase_migrations/        # Histórico de migrações

```│   ├── 001_initial_schema.sql

backend/migrations/│   ├── 002_add_personalization.sql

├── schema.sql                     # Base schema completo (cópia V001)│   └── 003_simplify_models.sql

├── run_migrations.py              # Python migration runner└── README.md                   # Este arquivo

├── apply-migrations.ps1           # PowerShell migration runner```

├── versions/

│   └── 001_initial_schema.sql     # Base migration - todas tabelas, enums, indices, triggers, RLS## 🚀 Como Usar

└── README.md                      # Este arquivo

```### **Exportar Schema Atual do Supabase**



---```bash

# Gera um dump do schema atual em migrations/schema.sql

## 🎯 O que Mudoupython scripts/dump_supabase_schema.py

```

Este é um **novo projeto Supabase** começando do zero. As mudanças principais:

**Quando fazer:**

✅ **Migrações antigas removidas** (supabase_migrations/)  - Após fazer mudanças no Supabase Dashboard

✅ **Nova estrutura de versions/** para futuras migrations  - Antes de commitar alterações

✅ **schema.sql** é agora a base do projeto (cópia de V001)  - Para fins de documentação

✅ **Scripts automáticos** para aplicar schema  

### **Aplicar Migrações no Supabase**

---

#### **Opção 1: Via Supabase CLI (Recomendado)**

## 🚀 3 Formas de Aplicar o Schema

```bash

### **1️⃣ Forma Manual (Via Dashboard Supabase) - MAIS SIMPLES**# Instalar CLI (uma vez)

npm install -g supabase

**Melhor para:** Primeira vez, testes rápidos

# Aplicar migrations

1. Acesse [Supabase Dashboard](https://supabase.com)supabase db push

2. Selecione seu projeto

3. Vá para **SQL Editor**# Listar migrations

4. Clique em **New Query**supabase migration list

5. Abra `backend/migrations/schema.sql` e copie todo conteúdo```

6. Cole na editor do Supabase

7. Clique em **Run**#### **Opção 2: Manualmente via SQL Editor**

8. ✅ Pronto!

1. Acesse [https://supabase.com/dashboard](https://supabase.com/dashboard)

**Saída esperada:** Sem erros, todas as tabelas criadas2. Vá para seu projeto → **SQL Editor**

3. Crie uma nova query

---4. Copie e cole o conteúdo de `supabase_migrations/001_*.sql`

5. Execute

### **2️⃣ Via Python Script - RECOMENDADO PARA DEV**

#### **Opção 3: Via Python Script**

**Melhor para:** Desenvolvimento, automação local

```bash

#### Setup:python scripts/apply_migrations.py

```

```bash

# 1. Instalar dependências## 📝 Estrutura das Migrações

pip install python-dotenv psycopg2-binary

Cada arquivo de migração segue o padrão:

# 2. Criar arquivo .env em backend/

# backend/.env```sql

DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@db.XXXXX.supabase.co:5432/postgres-- supabase_migrations/NNN_description.sql

-- NNN: número sequencial

# Encontre suas credenciais em:-- description: descrição curta do que foi feito

# Supabase Dashboard → Project Settings → Database → Connection String (URI)

```-- Adicione seu SQL abaixo

CREATE TABLE IF NOT EXISTS users (

#### Executar:    id UUID PRIMARY KEY,

    email TEXT UNIQUE NOT NULL,

```bash    created_at TIMESTAMP DEFAULT NOW()

# Via PowerShell / Terminal);

python backend/migrations/run_migrations.py```

```

## 🔍 Visualizar Schema

**Saída esperada:**

### **No Banco Local**

```

2025-10-31 14:30:00 - INFO - ✅ Connected to Supabase database```bash

2025-10-31 14:30:01 - INFO - Found 1 migration(s)# Conectar ao Supabase PostgreSQL

2025-10-31 14:30:01 - INFO - Running 1 migration(s)...psql postgresql://postgres:password@localhost:5432/postgres

2025-10-31 14:30:01 - INFO - ⏳ Applying migration: 001_initial_schema.sql```

2025-10-31 14:30:05 - INFO - ✅ Migration applied successfully: 001_initial_schema.sql

2025-10-31 14:30:05 - INFO - ✅ All migrations applied successfully!```sql

```-- Listar tabelas

\dt

---

-- Ver schema de uma tabela

### **3️⃣ Via Supabase CLI - PROFISSIONAL**\d table_name



**Melhor para:** Produção, múltiplos ambientes, CI/CD-- Exportar schema completo

pg_dump -s --no-acl --no-owner postgresql://user:pass@host:5432/db > schema.sql

#### Setup:```



```bash### **Via Supabase Dashboard**

# 1. Instalar CLI (uma vez)

npm install -g @supabase/cli1. Acesse seu projeto

2. **Database** → **Schemas** → **public**

# 2. Fazer login3. Veja todas as tabelas e colunas

supabase login

## 🔄 Versionamento

# 3. Linkar seu projeto

supabase link --project-ref YOUR_PROJECT_ID**Importante:** Sempre versione as migrações com Git!

```

```bash

#### Executar:# Antes de fazer mudanças no schema

git pull origin main

```bash

# PowerShell# Faça suas mudanças no Supabase Dashboard

.\backend\migrations\apply-migrations.ps1

# Exporte o novo schema

# Ou via CLI diretopython scripts/dump_supabase_schema.py

supabase db push

```# Crie uma nova migração

echo "CREATE TABLE ..." > migrations/supabase_migrations/004_new_feature.sql

---

# Commit

## 📊 Comparaçãogit add migrations/

git commit -m "Add new feature schema"

| Forma | Setup | Facilidade | Automação | Produção |git push origin your-branch

|-------|-------|-----------|-----------|----------|```

| **Manual** | ⭐ 0 min | ⭐⭐⭐ Muito fácil | ❌ Não | ❌ Não |

| **Python** | ⭐⭐ 5 min | ⭐⭐ Média | ✅ Sim | ✅ Sim |## ⚠️ Boas Práticas

| **CLI** | ⭐⭐⭐ 10 min | ⭐⭐ Média | ✅ Sim | ✅ Sim |

1. ✅ **Sempre versione mudanças** - Commit antes de fazer mudanças no schema

---2. ✅ **Teste localmente primeiro** - Use Supabase CLI com `supabase start`

3. ✅ **Documente migrações** - Adicione comentários explicando o porquê

## ✅ Validação Pós-Aplicação4. ✅ **Review antes de merge** - Peça para revisor ver as mudanças de schema

5. ✅ **Use transactions** - Quando possível, envolva migrações em `BEGIN; ... COMMIT;`

Após aplicar o schema, valide via Python:

## ❌ NÃO Faça

```python

import os1. 🚫 Renomear tabelas/colunas sem criar migração

from dotenv import load_dotenv2. 🚫 Deletar dados direto no Dashboard sem backup

import psycopg23. 🚫 Fazer múltiplas mudanças sem versioná-las

4. 🚫 Aplicar migrations manualmente sem documentar

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')## 📚 Referências



conn = psycopg2.connect(DATABASE_URL)- [Supabase Migrations Docs](https://supabase.com/docs/guides/cli/local-development#migrations)

cursor = conn.cursor()- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

- [Alembic Migration Tool](https://alembic.sqlalchemy.org/) (referência, não usamos)

# Contar tabelas criadas

cursor.execute("""---

    SELECT COUNT(*) FROM information_schema.tables 

    WHERE table_schema = 'public'**Última atualização:** 31 de outubro de 2025

""")
count = cursor.fetchone()[0]
print(f"✅ Tables created: {count} (expected: 6)")

# Listar tabelas
cursor.execute("""
    SELECT table_name FROM information_schema.tables 
    WHERE table_schema = 'public' 
    ORDER BY table_name
""")
tables = cursor.fetchall()
for table in tables:
    print(f"  ✓ {table[0]}")

conn.close()
```

**Esperado:**
```
✅ Tables created: 6 (expected: 6)
  ✓ beaches
  ✓ chat_messages
  ✓ forecasts
  ✓ saved_forecasts
  ✓ user_profiles
  ✓ users
```

---

## 🔄 Adicionar Novas Migrations

Para futuras alterações ao schema:

1. Crie novo arquivo em `versions/`:
```
versions/002_add_new_feature.sql
```

2. Escreva apenas as mudanças:
```sql
-- Migration: V002 - Add new feature
-- Date: DD de mês de YYYY
-- Description: Brief description

ALTER TABLE users ADD COLUMN new_column TEXT;
CREATE INDEX idx_new_column ON users(new_column);
```

3. Execute normalmente:
```bash
python backend/migrations/run_migrations.py
```

---

## ⚠️ Importante

### Credenciais

**Nunca** commite `.env` com credenciais reais! Adicione a `.gitignore`:

```bash
echo "backend/.env" >> .gitignore
```

### Backup

Se tem dados existentes, faça backup antes:

```bash
# Via Supabase Dashboard → Settings → Backups
# Ou via CLI
supabase db push --dry-run
```

### RLS Policies

As policies estão habilitadas mas requerem usuários autenticados. Em desenvolvimento:

```sql
-- Desabilitar RLS temporariamente (não fazer em produção!)
ALTER TABLE users DISABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles DISABLE ROW LEVEL SECURITY;
-- ... etc
```

---

## 🐛 Troubleshooting

**Erro: "relation already exists"**
- Migration foi aplicada antes, é seguro ignorar

**Erro: "permission denied"**
- Verifique credenciais no `.env`
- String deve ser: `postgresql://postgres:PASSWORD@db.XXXXX.supabase.co:5432/postgres`

**Erro: "DATABASE_URL not found"**
- Certifique-se que `.env` está em `backend/` e contém `DATABASE_URL=...`

**RLS policies falhando**
- Verifique que Supabase Auth está configurado
- Policies requerem `auth.uid()` funcional

---

## 📚 Referências

- [Supabase SQL Editor](https://supabase.com/docs/guides/database)
- [PostgreSQL Docs](https://www.postgresql.org/docs/)
- [Row Level Security](https://supabase.com/docs/guides/auth/row-level-security)
- [Supabase CLI](https://supabase.com/docs/reference/cli/introduction)

---

## 📝 Histórico

| Versão | Data | Descrição |
|--------|------|-----------|
| V001 | 2025-10-31 | Initial schema - Fresh database setup |
