# 📊 Visualizar Dados no PostgreSQL - Guia Completo

Depois de refatorar para PostgreSQL, você pode visualizar seus dados de várias formas. Este guia mostra todas as opções.

---

## 🥇 Opção 1: DBeaver (Recomendada - GUI Profissional)

### O que é?
Ferramenta GUI gratuita e poderosa para gerenciar bancos de dados SQL (incluindo PostgreSQL).

### Instalação
```bash
# Windows: Download direto
https://dbeaver.io/download/

# Ou via Chocolatey
choco install dbeaver
```

### Configuração

1. Abra DBeaver
2. Menu: `Database` → `New Database Connection`
3. Selecione `PostgreSQL` e clique `Next`
4. Preencha os dados:
   ```
   Server Host: localhost
   Port: 5432
   Database: surforecast_db
   Username: surforecast
   Password: surforecast_dev
   ```
5. Clique `Test Connection` para verificar
6. Clique `Finish`

### Como Usar

```
Navegação (à esquerda):
├── Connections
│   └── surforecast_db
│       ├── Schemas
│       │   └── public
│       │       ├── Tables
│       │       │   ├── users
│       │       │   ├── beaches
│       │       │   ├── forecasts
│       │       │   └── ...
│       │       ├── Views
│       │       └── Functions
```

**Explorar Dados:**
1. Expanda `Connections` → `surforecast_db` → `public` → `Tables`
2. Clique em `users` (por exemplo)
3. Abra aba `Data` para ver dados
4. Clique em `SQL` para editar query

**Executar Queries:**
1. Menu: `SQL` → `SQL Script` (ou Ctrl+Alt+S)
2. Digite sua query:
   ```sql
   SELECT * FROM users;
   SELECT COUNT(*) FROM forecasts;
   ```
3. Selecione a query
4. Pressione `Ctrl+Enter` ou clique `Execute`
5. Veja resultado na aba `Results`

**Exportar Dados:**
1. Clique direito na tabela
2. `Export Data` → escolha formato (CSV, JSON, Excel)
3. Configure opções
4. Clique `Start`

---

## 🥈 Opção 2: pgAdmin (GUI Web-based)

### O que é?
Ferramenta GUI web para PostgreSQL, roda em browser.

### Acesso

Quando você roda `docker-compose up`, pgAdmin já está disponível:
```
http://localhost:5050
```

### Login

```
Email: admin@admin.com
Password: admin
```

### Configuração do Servidor

1. Clique `Servers` na esquerda
2. Clique direito → `Create` → `Server`
3. Aba `General`:
   ```
   Name: SurForecast Dev
   ```
4. Aba `Connection`:
   ```
   Host name/address: postgres
   Port: 5432
   Maintenance database: postgres
   Username: surforecast
   Password: surforecast_dev
   ```
5. Clique `Save`

### Como Usar

```
Navegação (à esquerda):
├── Servers
│   └── SurForecast Dev
│       ├── Databases
│       │   └── surforecast_db
│       │       ├── Schemas
│       │       │   └── public
│       │       │       └── Tables
│       │       │           ├── users
│       │       │           ├── beaches
│       │       │           └── ...
```

**Ver Dados:**
1. Clique com direito em `users`
2. `View/Edit Data` → `All Rows`
3. Dados aparecem em nova aba

**Executar Queries:**
1. Clique direito em `surforecast_db`
2. `Query Tool` (ou Alt+Q)
3. Digite e execute queries
4. Veja resultados

---

## 🥉 Opção 3: Terminal - psql (CLI)

### O que é?
Cliente de linha de comando para PostgreSQL, direto no terminal.

### Conectar

```bash
# Pelo seu PC (se PostgreSQL está no Docker)
psql -h localhost -U surforecast -d surforecast_db

# Você será pedido pela senha: surforecast_dev

# Se não funcionar, tente via Docker
docker-compose exec postgres psql -U surforecast -d surforecast_db
```

### Comandos Úteis

```sql
-- Listar tabelas
\dt

-- Descrever tabela específica
\d users
\d+ users  (mais detalhes)

-- Ver estrutura de coluna
\d users.email

-- Listar tudo
\l        (databases)
\du       (users/roles)
\dn       (schemas)

-- Sair
\q

-- Help
\h SELECT
\?
```

### Queries SQL

```sql
-- Ver todos os usuários
SELECT * FROM users;

-- Ver com formatação
SELECT * FROM users \g

-- Ver poucas colunas
SELECT email, username FROM users;

-- Com condições
SELECT * FROM forecasts WHERE valid_at > NOW() - INTERVAL '1 day';

-- Contar registros
SELECT COUNT(*) FROM users;
SELECT table_name, row_count FROM (
  SELECT table_name, (regexp_split_to_array(schemaname||'.'||tablename, '.'))[2] AS row_count
  FROM pg_stat_user_tables
) t;

-- Informações sobre conexão
\conninfo

-- Salvar output em arquivo
\o /tmp/output.sql
SELECT * FROM users;
\o

-- Executar arquivo
\i /path/to/file.sql

-- Medir tempo de query
\timing

-- Sair sem salvar
\q
```

---

## 4️⃣ Opção 4: VS Code - SQL Tools Extension

### Instalação

1. Abra VS Code
2. Extensions (Ctrl+Shift+X)
3. Procure: `SQL Tools` (mtxr.sqltools)
4. Instale
5. Procure: `SQLTools PostgreSQL/Redshift Driver`
6. Instale

### Configuração

1. Clique no ícone SQL Tools na sidebar (esquerda)
2. Clique `Add New Connection`
3. Selecione `PostgreSQL`
4. Preencha:
   ```
   Server: localhost
   Port: 5432
   Database: surforecast_db
   Username: surforecast
   Password: surforecast_dev
   ```
5. Clique `Save Connection`

### Como Usar

1. Crie arquivo `.sql` (ex: `query.sql`)
2. Digite sua query:
   ```sql
   SELECT * FROM users;
   ```
3. Ctrl+Shift+E (Execute Query)
4. Resultado aparece no painel de output
5. Ctrl+Shift+P e `SQL Tools: Show Output Channel`

---

## 5️⃣ Opção 5: DataGrip (IDE Profissional Paga)

### O que é?
IDE completa da JetBrains para SQL, muito poderosa mas paga.

### Configuração

1. Abra DataGrip
2. `Data Sources` → `New` → `PostgreSQL`
3. Preencha conexão
4. Test
5. OK

**Não vou entrar em detalhes pois é paga, mas é excelente se você tem licença.**

---

## 🔍 Queries Úteis para Exploração

### Estrutura do Banco

```sql
-- Listar todas as tabelas com seus tamanhos
SELECT 
  tablename,
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Listar colunas de uma tabela
SELECT 
  column_name, 
  data_type, 
  is_nullable
FROM information_schema.columns
WHERE table_name = 'users';

-- Ver índices
SELECT * FROM pg_indexes WHERE schemaname = 'public';

-- Ver constraints
SELECT constraint_name, constraint_type, table_name
FROM information_schema.table_constraints
WHERE table_schema = 'public';
```

### Dados - Contagens

```sql
-- Contar registros por tabela
SELECT 'users' as table_name, COUNT(*) as count FROM users
UNION ALL
SELECT 'beaches', COUNT(*) FROM beaches
UNION ALL
SELECT 'forecasts', COUNT(*) FROM forecasts
UNION ALL
SELECT 'saved_forecasts', COUNT(*) FROM saved_forecasts
UNION ALL
SELECT 'chat_messages', COUNT(*) FROM chat_messages;

-- Usuários mais ativos
SELECT u.username, COUNT(f.id) as forecast_count
FROM users u
LEFT JOIN forecasts f ON u.id = f.user_id
GROUP BY u.id, u.username
ORDER BY forecast_count DESC
LIMIT 10;
```

### Performance

```sql
-- Ver tabelas sem índices
SELECT * FROM pg_stat_user_tables ORDER BY seq_scan DESC LIMIT 10;

-- Ver queries lentas (se log habilitado)
SELECT query, calls, mean_time FROM pg_stat_statements 
ORDER BY mean_time DESC LIMIT 10;

-- Tamanho total do banco
SELECT pg_size_pretty(pg_database_size(current_database()));

-- Conexões ativas
SELECT * FROM pg_stat_activity WHERE datname = 'surforecast_db';
```

---

## 🎯 Recomendação Pessoal

| Situação | Melhor Opção |
|----------|--------------|
| Primeira vez | **DBeaver** - fácil e intuitivo |
| Usar web | **pgAdmin** - já vem no Docker |
| Queries rápidas | **psql** - terminal é mais rápido |
| VS Code lover | **SQL Tools** - integrado no editor |
| Time profissional | **DataGrip** - melhor experiência |

---

## 📝 Exemplo Completo: Explorar Dados

```bash
# 1. Abrir DBeaver
# 2. Conectar conforme acima
# 3. Expandir: Connections → surforecast_db → Tables
# 4. Clicar em "users", abrir aba "Data"
# 5. Clicar em "SQL" para ver query gerada
# 6. Modificar para:
SELECT 
    id, 
    email, 
    username, 
    is_active, 
    created_at
FROM public.users
WHERE is_active = true
ORDER BY created_at DESC;

# 7. Executar (Ctrl+Enter)
# 8. Ver resultados no painel inferior
# 9. Clicar em qualquer linha para ver detalhes completos
```

---

**Escolha sua ferramenta favorita e comece a explorar! 🚀**
