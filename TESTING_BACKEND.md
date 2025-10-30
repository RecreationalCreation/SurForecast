# 🧪 Como Testar o Backend com Supabase

## ✅ Teste 1: Verificar Conexão com Supabase

```bash
cd backend
python quick_test.py
```

**Resultado esperado:**
```
[OK] Conectado! PostgreSQL: 17.6 on aarch64-unknown-linux-gnu...
[OK] 9 tabelas encontradas
[OK] TUDO OK! Todas as tabelas necessarias existem!
```

---

## ✅ Teste 2: Iniciar Backend Localmente

```bash
cd backend
# Ativar ambiente virtual (se necessário)
python -m uvicorn app.main:app --reload
```

Ou com Docker:

```bash
docker-compose up -d backend
```

**Resultado esperado:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

---

## ✅ Teste 3: Testar Health Check

```bash
curl http://localhost:8000/health
```

**Resultado esperado:**
```json
{"status": "ok"}
```

---

## ✅ Teste 4: Testar Endpoints da API

### Listar Previsões
```bash
curl http://localhost:8000/forecasts/
```

### Criar Praia (exemplo)
```bash
curl -X POST http://localhost:8000/beaches/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Praia de Teste",
    "country": "Brasil",
    "region": "São Paulo",
    "latitude": -23.5505,
    "longitude": -46.6333
  }'
```

---

## ✅ Teste 5: Verificar Logs do Backend

```bash
# Se usando Docker
docker logs surfforecast-backend -f
```

---

## ❌ Se Algo Não Funcionar

### Erro: "Can't connect to Supabase"

1. Verifique o `.env`:
   ```bash
   cat .env | grep DATABASE_URL
   ```

2. Teste a conexão diretamente:
   ```bash
   python quick_test.py
   ```

3. Verifique se tem internet

### Erro: "Table does not exist"

1. Verifique se as migrations foram aplicadas:
   ```bash
   # No painel Supabase > SQL Editor
   SELECT COUNT(*) FROM users;
   ```

2. Se vazio, volte ao `SUPABASE_SETUP_GUIDE.md` e aplique o SQL

### Erro: "Event loop"

Se receber erro sobre `ProactorEventLoop`, você está no Windows. Isso já foi corrigido nos scripts, mas se receber em outro lugar:

```python
# Adicione no início do script
import asyncio
import sys
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
```

---

## 🚀 Próximos Passos

1. ✅ Testar endpoints da API
2. ✅ Implementar features novas
3. ✅ Deploy em produção

---

**Sucesso! 🎉**
