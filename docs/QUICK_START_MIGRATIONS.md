# 🚀 QUICK START - Aplicar Schema no Supabase

**Tempo:** 5 minutos para qualquer das 3 formas

---

## ⚡ Forma 1: Manual (MAIS RÁPIDO - 2 min)

```
1. Acesse https://supabase.com/dashboard
2. Selecione seu projeto
3. Vá para SQL Editor → New Query
4. Abra: backend/migrations/schema.sql
5. Copie todo conteúdo (Ctrl+A, Ctrl+C)
6. Cole no editor do Supabase
7. Clique em Run (ou Ctrl+Enter)
8. ✅ Pronto! Tabelas criadas
```

**Saída esperada:** Sem erros, nenhuma mensagem = sucesso

---

## ⚡ Forma 2: Python Script (RECOMENDADO - 3 min)

```bash
# 1. Instalar dependências (primeira vez)
pip install python-dotenv psycopg2-binary

# 2. Criar backend/.env com suas credenciais
# Encontre em: Supabase Dashboard → Project Settings → Database → Connection String
# Copie a string PostgreSQL (URI)

# 3. Criar arquivo: backend/.env
# Conteúdo:
# DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@db.XXXXX.supabase.co:5432/postgres

# 4. Executar
python backend/migrations/run_migrations.py

# ✅ Pronto! Script faz tudo automático
```

**Saída esperada:**
```
✅ Connected to Supabase database
Found 1 migration(s)
Running 1 migration(s)...
⏳ Applying migration: 001_initial_schema.sql
✅ Migration applied successfully: 001_initial_schema.sql
✅ All migrations applied successfully!
```

---

## ⚡ Forma 3: Supabase CLI (PROFISSIONAL - 5 min)

```bash
# 1. Instalar CLI (primeira vez)
npm install -g @supabase/cli

# 2. Fazer login
supabase login

# 3. Encontrar seu project ID
# Supabase Dashboard → Project Settings → General → Project ID (copiar)

# 4. Linkar projeto
supabase link --project-ref YOUR_PROJECT_ID

# 5. Executar script
.\backend\migrations\apply-migrations.ps1

# ✅ Pronto! CLI aplicar tudo
```

---

## 📊 Qual Forma Escolher?

| Cenário | Use |
|---------|-----|
| "Quero fazer rápido" | Forma 1 (Manual) |
| "Desenvolvimento local" | Forma 2 (Python) |
| "Produção/CI-CD" | Forma 3 (CLI) |
| "Primeira vez" | Forma 1 (Manual) |

---

## ✅ Validar Se Funcionou

Depois de aplicar, valide que as 6 tabelas foram criadas:

**Via Supabase Dashboard:**
1. Vá para Database → Tables
2. Você deve ver:
   - beaches
   - chat_messages
   - forecasts
   - saved_forecasts
   - user_profiles
   - users

**Via Python (para dev):**
```python
from app.services.supabase_client import supabase_client

# Testar conexão
response = supabase_client.table("users").select("*").execute()
print("✅ Sucesso! BD está pronta")
```

---

## ❓ Problemas?

**"Erro: already exists"**
→ Migration foi aplicada antes, é normal. Ignore.

**"Erro: permission denied"**
→ Verifique DATABASE_URL no .env, deve ter password certo

**"Erro: DATABASE_URL not found"**
→ Coloque .env em backend/, não na raiz

**Mais problemas?**
→ Veja `backend/migrations/README.md` seção Troubleshooting

---

## 📚 Próximas Mudanças

Para adicionar futuras migrations:

```
1. Crie: versions/002_seu_nome.sql
2. Escreva apenas as mudanças:
   ALTER TABLE users ADD COLUMN new_field TEXT;
3. Execute: python backend/migrations/run_migrations.py
4. ✅ Pronto!
```

---

**Escolha uma forma acima e execute. Tudo está pronto!** ✅
