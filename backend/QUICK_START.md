# 🚀 Quick Start - PostgreSQL Backend

> **Antes:** SQLite (desenvolvimento) + PostgreSQL (produção) = confuso  
> **Depois:** PostgreSQL (sempre) = simples e confiável

---

## ⚡ Início Rápido (5 minutos)

```bash
# 1. Inicie Docker Compose
docker-compose up -d

# 2. Aguarde logs mostrarem sucesso
docker-compose logs -f backend
# Procure por: "✅ Database initialized and migrations applied!"

# 3. Backend está rodando em http://localhost:8000
# Database está em localhost:5432
```

---

## 📍 Visualizar Dados

### Opção 1: DBeaver (Mais Fácil)
```
1. Baixe: https://dbeaver.io/download/
2. Conexão: PostgreSQL
3. Host: localhost | Port: 5432
4. User: surforecast | Pass: surforecast_dev
5. Database: surforecast_db
```

### Opção 2: pgAdmin (Web)
```
http://localhost:5050
Email: admin@admin.com
Password: admin
```

### Opção 3: Terminal (psql)
```bash
psql -h localhost -U surforecast -d surforecast_db
\dt              # Listar tabelas
SELECT * FROM users;  # Ver dados
\q              # Sair
```

---

## 🔧 Tarefas Comuns

### Criar Nova Tabela/Coluna

```bash
# 1. Faça mudanças no modelo (app/models/*)
# 2. Crie migration
alembic revision --autogenerate -m "Add new field"

# 3. Revise o arquivo criado (migrations/versions/*)
# 4. Aplique
alembic upgrade head
```

### Testar

```bash
pytest tests/ -v
```

### Limpar Dados

```bash
# Remover dados mas manter schema
python scripts/clean_database.py

# Ver estatísticas
python scripts/clean_database.py --stats
```

### Reset Completo

```bash
# Deleta e recria schema
python scripts/reset_postgres_db.py

# Reaplicar migrations
alembic upgrade head
```

### Desfazer Migration

```bash
# Ver histórico
alembic history --verbose

# Reverter última
alembic downgrade -1

# Remover do histórico
python scripts/clean_migration.py <migration_id>
```

---

## 📊 Estrutura de Dados

```
surforecast_db/
├── users               (contas de usuário)
├── user_profiles       (preferências de surf)
├── beaches             (dados de praias)
├── forecasts           (previsões de ondas)
├── saved_forecasts     (forecasts salvos)
├── chat_messages       (histórico de chat)
├── user_forecast_score (scoring/personalization)
└── alembic_version     (migrations aplicadas)
```

---

## 🌍 Variáveis de Ambiente (.env)

```bash
# Docker PostgreSQL
DB_USER=surforecast
DB_PASSWORD=surforecast_dev
DB_NAME=surforecast_db

# API
BACKEND_PORT=8000
FRONTEND_PORT=5173

# Testes (opcional)
TEST_DB_USER=surforecast
TEST_DB_PASSWORD=surforecast_dev
TEST_DB_NAME=surforecast_test_db
```

---

## 🆘 Troubleshooting

### "Connection refused"
```bash
# Verificar se PostgreSQL está rodando
docker-compose ps

# Reiniciar
docker-compose down
docker-compose up -d
```

### "Database does not exist"
```bash
# Recriar do zero
python scripts/reset_postgres_db.py
alembic upgrade head
```

### Testes falhando
```bash
# Tentar limpar
python scripts/clean_database.py

# Rodar novamente
pytest tests/ -v
```

---

## 📚 Documentação Completa

- [`CHANGES_POSTGRESQL_REFACTOR.md`](./CHANGES_POSTGRESQL_REFACTOR.md) - Detalhes técnicos
- [`scripts/README.md`](./scripts/README.md) - Scripts disponíveis
- [`REFACTORING_SUMMARY.md`](./REFACTORING_SUMMARY.md) - Resumo executivo

---

## 💡 Dica: Verificar Status

```bash
# Ver tabelas
psql -h localhost -U surforecast -d surforecast_db -c "\dt"

# Ver tamanho do banco
psql -h localhost -U surforecast -d surforecast_db -c "SELECT pg_size_pretty(pg_database_size(current_database()));"

# Ver migrations aplicadas
psql -h localhost -U surforecast -d surforecast_db -c "SELECT * FROM alembic_version ORDER BY version_num;"
```

---

**Tudo pronto! Comece a usar PostgreSQL agora! 🎉**
