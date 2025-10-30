````markdown
# 🔧 Como Aplicar Migrations ao Supabase

Como houve problemas de conectividade entre Windows e Supabase, você precisará aplicar as migrations **manualmente** via painel Supabase.

## ✅ Passo 1: Abrir o SQL Editor do Supabase

1. Vá para **https://app.supabase.com**
2. Selecione seu projeto `gkvevvpupouczcmhnjsp`
3. Na barra lateral, clique em **SQL Editor** (ou vá para **SQL**)
4. Clique em **"New Query"** para criar uma nova query

## ✅ Passo 2: Copiar o SQL

1. Abra o arquivo: `backend/SUPABASE_MIGRATIONS.sql`
2. **Copie TODO o conteúdo** (Ctrl+A, Ctrl+C)

## ✅ Passo 3: Executar no Supabase

1. No SQL Editor do Supabase, **cole** o SQL (Ctrl+V)
2. Clique no botão **"Run"** (ou pressione Ctrl+Enter)
3. Aguarde a conclusão

## ✅ Passo 4: Verificar se Funcionou

Se ver uma mensagem como:
```
Query executed successfully
```

Perfeito! ✅ As migrations foram aplicadas!

Se ver um erro, verifique:
- Se o SQL foi colado completamente
- Se há tabelas que já existem (pode ser normal se rodou antes)

## 🔍 Para Verificar as Tabelas Criadas

Execute esta query no SQL Editor:

```sql
-- Ver todas as tabelas criadas
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public'
ORDER BY table_name;
```

Você deve ver:
- `users`
- `beaches`
- `forecasts`
- `user_profiles`
- `chat_messages`
- `favorite_beaches`
- `saved_forecasts`
- `user_forecast_scores`
- `alembic_version`

## 📝 Próximos Passos

Após confirmar que as migrations foram aplicadas:

1. ✅ Testar conexão do backend com Supabase
2. ✅ Remover PostgreSQL do docker-compose.yml
3. ✅ Testar a API

---

**Precisa de ajuda?** Me chama!

````