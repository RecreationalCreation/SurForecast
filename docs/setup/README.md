# 🔧 Setup e Desenvolvimento

## ⚡ Quick Start (5 minutos)

```bash
# 1. Clonar e entrar no diretório
cd SurForecast

# 2. Iniciar com Docker
docker-compose up -d

# 3. Verificar logs
docker-compose logs -f backend

# 4. Acessar aplicação
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

## 📋 Pré-requisitos

- Docker e Docker Compose
- Python 3.12+ (para desenvolvimento local)
- Node.js 18+ (para desenvolvimento frontend)

## 🌍 Variáveis de Ambiente

Criar arquivo `.env` na raiz (veja `.env.example`):

```bash
# Database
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

## 🖥️ Desenvolvimento Local

### Backend

```bash
cd backend

# Criar ambiente virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Instalar dependências
pip install -r requirements.txt

# Executar servidor
python -m uvicorn app.main:app --reload

# Testes
pytest tests/ -v

# Limpar dados
python scripts/clean_database.py
```

### Frontend

```bash
cd frontend

# Instalar dependências
npm install

# Servidor de desenvolvimento
npm run dev

# Build para produção
npm run build
```

## 🐳 Docker

```bash
# Iniciar todos os serviços
docker-compose up -d

# Ver logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Parar
docker-compose down

# Rebuild após mudanças em requirements.txt
docker-compose up -d --build
```

## 🗄️ Banco de Dados

### DBeaver (Recomendado)

1. Baixe em https://dbeaver.io/download/
2. Nova conexão PostgreSQL
3. Host: localhost | Port: 5432
4. User: surforecast | Password: surforecast_dev
5. Database: surforecast_db

### pgAdmin (Web)

```
http://localhost:5050
Email: admin@admin.com
Password: admin
```

### psql (Terminal)

```bash
psql -h localhost -U surforecast -d surforecast_db
\dt                    # Listar tabelas
SELECT * FROM users;   # Ver dados
\q                     # Sair
```

## 🔄 Migrations

```bash
cd backend

# Ver histórico
alembic history --verbose

# Criar nova migration
alembic revision --autogenerate -m "Descrição da mudança"

# Aplicar migrations
alembic upgrade head

# Reverter última
alembic downgrade -1
```

## 🧪 Testes

```bash
cd backend

# Todos os testes
pytest tests/ -v

# Teste específico
pytest tests/test_forecast_service.py -v

# Com cobertura
pytest tests/ --cov=app
```

## 📊 Dados Úteis

```bash
# Ver versão do PostgreSQL
psql -h localhost -U surforecast -d surforecast_db -c "SELECT version();"

# Ver tamanho do banco
psql -h localhost -U surforecast -d surforecast_db -c "SELECT pg_size_pretty(pg_database_size(current_database()));"

# Ver migrations aplicadas
psql -h localhost -U surforecast -d surforecast_db -c "SELECT * FROM alembic_version;"
```

## 🆘 Troubleshooting

### "Connection refused"

```bash
# Verificar se containers estão rodando
docker-compose ps

# Reiniciar
docker-compose down
docker-compose up -d
```

### "Database does not exist"

```bash
# Reset completo
python backend/scripts/reset_postgres_db.py
alembic upgrade head
```

### Testes falhando

```bash
# Limpar dados
python backend/scripts/clean_database.py

# Rodar novamente
pytest tests/ -v
```

## 📚 Documentação Adicional

- [Backend](./backend) - Documentação técnica do backend
- [Histórico](./historical) - Documentos de referência e análises antigas

---

**Pronto para começar! 🚀**
