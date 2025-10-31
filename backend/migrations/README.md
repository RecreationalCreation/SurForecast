# 📊 Migrations - Supabase PostgreSQL

Este diretório contém o schema e histórico de migrações do banco de dados Supabase.

## 📁 Estrutura

```
migrations/
├── schema.sql                  # Snapshot atual do schema (gerado automaticamente)
├── supabase_migrations/        # Histórico de migrações
│   ├── 001_initial_schema.sql
│   ├── 002_add_personalization.sql
│   └── 003_simplify_models.sql
└── README.md                   # Este arquivo
```

## 🚀 Como Usar

### **Exportar Schema Atual do Supabase**

```bash
# Gera um dump do schema atual em migrations/schema.sql
python scripts/dump_supabase_schema.py
```

**Quando fazer:**
- Após fazer mudanças no Supabase Dashboard
- Antes de commitar alterações
- Para fins de documentação

### **Aplicar Migrações no Supabase**

#### **Opção 1: Via Supabase CLI (Recomendado)**

```bash
# Instalar CLI (uma vez)
npm install -g supabase

# Aplicar migrations
supabase db push

# Listar migrations
supabase migration list
```

#### **Opção 2: Manualmente via SQL Editor**

1. Acesse [https://supabase.com/dashboard](https://supabase.com/dashboard)
2. Vá para seu projeto → **SQL Editor**
3. Crie uma nova query
4. Copie e cole o conteúdo de `supabase_migrations/001_*.sql`
5. Execute

#### **Opção 3: Via Python Script**

```bash
python scripts/apply_migrations.py
```

## 📝 Estrutura das Migrações

Cada arquivo de migração segue o padrão:

```sql
-- supabase_migrations/NNN_description.sql
-- NNN: número sequencial
-- description: descrição curta do que foi feito

-- Adicione seu SQL abaixo
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);
```

## 🔍 Visualizar Schema

### **No Banco Local**

```bash
# Conectar ao Supabase PostgreSQL
psql postgresql://postgres:password@localhost:5432/postgres
```

```sql
-- Listar tabelas
\dt

-- Ver schema de uma tabela
\d table_name

-- Exportar schema completo
pg_dump -s --no-acl --no-owner postgresql://user:pass@host:5432/db > schema.sql
```

### **Via Supabase Dashboard**

1. Acesse seu projeto
2. **Database** → **Schemas** → **public**
3. Veja todas as tabelas e colunas

## 🔄 Versionamento

**Importante:** Sempre versione as migrações com Git!

```bash
# Antes de fazer mudanças no schema
git pull origin main

# Faça suas mudanças no Supabase Dashboard

# Exporte o novo schema
python scripts/dump_supabase_schema.py

# Crie uma nova migração
echo "CREATE TABLE ..." > migrations/supabase_migrations/004_new_feature.sql

# Commit
git add migrations/
git commit -m "Add new feature schema"
git push origin your-branch
```

## ⚠️ Boas Práticas

1. ✅ **Sempre versione mudanças** - Commit antes de fazer mudanças no schema
2. ✅ **Teste localmente primeiro** - Use Supabase CLI com `supabase start`
3. ✅ **Documente migrações** - Adicione comentários explicando o porquê
4. ✅ **Review antes de merge** - Peça para revisor ver as mudanças de schema
5. ✅ **Use transactions** - Quando possível, envolva migrações em `BEGIN; ... COMMIT;`

## ❌ NÃO Faça

1. 🚫 Renomear tabelas/colunas sem criar migração
2. 🚫 Deletar dados direto no Dashboard sem backup
3. 🚫 Fazer múltiplas mudanças sem versioná-las
4. 🚫 Aplicar migrations manualmente sem documentar

## 📚 Referências

- [Supabase Migrations Docs](https://supabase.com/docs/guides/cli/local-development#migrations)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Alembic Migration Tool](https://alembic.sqlalchemy.org/) (referência, não usamos)

---

**Última atualização:** 31 de outubro de 2025
