# 🔥 QUICK COMMANDS - Supabase + SurForecast

## 🧪 Teste Rápido

```bash
# Verificar conexão com Supabase
cd backend
python quick_test.py
```

**Output esperado:**
```
[OK] Conectado! PostgreSQL: 17.6...
[OK] 9 tabelas encontradas
[OK] TUDO OK!
```

---

## 🚀 Iniciar Aplicação

### Opção 1: Docker (Recomendado)
```bash
# Iniciar backend + frontend
docker-compose up -d

# Ver logs
docker-compose logs -f

# Parar
docker-compose down
```

### Opção 2: Local (Desenvolvimento)
```bash
# Terminal 1: Backend
cd backend
python -m uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend
npm install
npm run dev
```

---

## 🌐 Acessar Aplicação

- **Frontend:** http://localhost:5173
- **Backend:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

---

## 📊 Verificar Status

### Verificar Saúde do Backend
```bash
curl http://localhost:8000/health
```

### Ver Logs do Backend
```bash
docker logs surfforecast-backend -f
```

### Ver Logs do Frontend
```bash
docker logs surfforecast-frontend -f
```

---

## 🗄️ Banco de Dados

### Conectar ao Supabase via Painel
1. https://app.supabase.com
2. Selecionar projeto `gkvevvpupouczcmhnjsp`
3. SQL Editor → New Query

### Queries Úteis
```sql
-- Ver todas as tabelas
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public' ORDER BY table_name;

-- Contar usuários
SELECT COUNT(*) FROM users;

-- Ver previsões recentes
SELECT * FROM forecasts ORDER BY created_at DESC LIMIT 10;

-- Ver praias
SELECT * FROM beaches;
```

---

## 🔐 Gerenciar Credenciais

### Ver DATABASE_URL
```bash
cat .env | grep DATABASE_URL
```

### Atualizar PASSWORD do Supabase
1. Ir para Supabase Dashboard
2. Settings → Database → Reset database password
3. Atualizar `.env`

---

## 📝 Logs e Debug

### Backend com Debug
```bash
cd backend
DEBUG=true python -m uvicorn app.main:app --reload
```

### Ver Queries SQL
No `.env`, mudar:
```
DB_ECHO=True   # Ver SQL queries
```

---

## 🐳 Docker Útil

```bash
# Rebuild depois de mudanças em requirements.txt
docker-compose up -d --build

# Remover containers e volumes
docker-compose down -v

# Ver imagens
docker images | grep surforecast

# Ver containers
docker ps -a | grep surforecast
```

---

## 🧹 Limpeza

### Remover Dados Locais do PostgreSQL (não mais necessário)
```bash
docker volume rm surforecast_postgres_data
```

### Limpar Cache de Build
```bash
docker builder prune
```

---

## 📈 Deploy (Próximo Passo)

### Opção 1: Railway (Recomendado)
```bash
npm install -g railway
railway link
railway up
```

### Opção 2: Render
```
https://render.com
1. Create Web Service
2. Connect repositório GitHub
3. Build: ./backend/Dockerfile
```

### Opção 3: Heroku
```bash
heroku login
heroku create your-app-name
git push heroku main
```

---

## 🆘 Troubleshooting

### Backend não conecta ao Supabase
```bash
# Testar conexão
python backend/quick_test.py

# Verificar .env
cat .env | grep DATABASE_URL

# Ver erro
docker logs surfforecast-backend
```

### Frontend não conecta ao Backend
```bash
# Verificar se backend está rodando
curl http://localhost:8000/health

# Ver erro no console do navegador
# F12 → Console
```

### Docker não inicia
```bash
# Reconstruir
docker-compose down -v
docker-compose up -d --build

# Ver erro
docker-compose logs backend
```

---

## 📚 Documentação Completa

- `SUPABASE_MIGRATION_SUMMARY.md` - Resumo completo
- `SUPABASE_SETUP_GUIDE.md` - Como configurar
- `TESTING_BACKEND.md` - Como testar
- `MIGRATION_CHECKLIST.md` - Checklist de itens

---

## 🎯 Próximas Tasks

- [ ] Iniciar aplicação com `docker-compose up`
- [ ] Testar API endpoints
- [ ] Implementar features novas
- [ ] Fazer deploy em produção

---

**Boa sorte! 🚀**
