````markdown
# 🚀 Quick Start - Backend

> **Backend:** FastAPI + PostgreSQL rodando no Docker

---

## ⚡ Início Rápido (5 minutos)

```bash
# 1. Na raiz do projeto, inicie Docker Compose
docker-compose up -d

# 2. Aguarde logs do backend
docker-compose logs -f backend

# Procure por: "✅ Database initialized and migrations applied!"

# 3. Backend está pronto em:
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
# Database: localhost:5432
```

---

## 📍 Visualizar Dados do Database

### Opção 1: DBeaver (Recomendado)
```
1. Baixe: https://dbeaver.io/download/
2. Nova conexão: PostgreSQL
3. Host: localhost
4. Port: 5432
5. User: surforecast
6. Password: surforecast_dev
7. Database: surforecast_db
```

### Opção 2: pgAdmin (Web)
```
URL: http://localhost:5050
Email: admin@admin.com
Password: admin
```

### Opção 3: psql (Terminal)
```bash
psql -h localhost -U surforecast -d surforecast_db

# Dentro do psql
\dt              # Listar tabelas
SELECT * FROM users;  # Ver dados
SELECT COUNT(*) FROM forecasts;  # Contar previsões
\q              # Sair
```

---

## 🔧 Tarefas Comuns

### Criar Nova Migração

```bash
cd backend

# Editar modelo em app/models/
# Depois:
alembic revision --autogenerate -m "Description da mudança"

# Revisar arquivo criado em migrations/versions/

# Aplicar
alembic upgrade head
```

### Testar

```bash
cd backend
pytest tests/ -v

# Teste específico
pytest tests/test_forecast_service.py::test_name -v
```

### Limpar Dados

```bash
cd backend

# Remover dados mas manter schema
python scripts/clean_database.py

# Reset completo (drop + create)
python scripts/reset_postgres_db.py

# Reaplicar migrations
alembic upgrade head
```

### Desfazer Última Migration

```bash
cd backend
alembic downgrade -1
```

---

## 📊 Estrutura do Backend

```
backend/
├── app/
│   ├── main.py           # Entrada FastAPI
│   ├── config.py         # Configurações
│   ├── database.py       # Setup do PostgreSQL
│   ├── api/              # Endpoints
│   ├── models/           # Modelos SQLAlchemy
│   ├── repositories/     # Acesso a dados
│   ├── schemas/          # Validação Pydantic
│   └── services/         # Lógica de negócio
├── migrations/           # Alembic versions
├── scripts/              # Utilitários
├── tests/                # Testes unitários
└── requirements.txt
```

---

## 🎯 Próximas Ações

- [ ] Explorar endpoints em http://localhost:8000/docs
- [ ] Visualizar dados no DBeaver
- [ ] Executar testes: `pytest tests/ -v`
- [ ] Criar primeira migração
- [ ] Implementar feature nova

---

## 📚 Documentação Completa

Veja [docs/backend/README.md](../../docs/backend/README.md) para detalhes técnicos completos.

---

**Pronto para desenvolver! 🚀**

````