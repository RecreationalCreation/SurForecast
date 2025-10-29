# SavedForecast - Comportamento do Sistema ✅

## 🎯 Resumo Executivo

**Previsões salvas NUNCA serão apagadas automaticamente**, mesmo que passem da data de validade!

---

## Fluxo Detalhado

### 1️⃣ Previsão Normal (SEM SavedForecast)

```
Forecast criada (2025-10-29)
    ↓
is_persistent = FALSE (padrão)
    ↓
Data expira (2025-10-30)
    ↓
Job de cleanup executa
    ↓
❌ DELETADA DO BANCO
```

**Duração**: Enquanto for válida (conforme `config.FORECAST_RETENTION_DAYS`)

---

### 2️⃣ Previsão Salva pelo Usuário

```
Forecast criada (2025-10-29)
    ↓
POST /api/personalization/forecasts/save
    ↓
SavedForecast criada
    ↓
is_persistent = TRUE ← PROTEGE A PREVISÃO
    ↓
Data expira (2025-10-30)
    ↓
Job de cleanup executa
    ↓
✅ PRESERVADA (é persistent!)
    ↓
Permanece no banco indefinidamente*
```

*Até que o usuário delete o SavedForecast

---

## Cenários Práticos

### Cenário A: Usuário salva e depois deleta

```
1. Usuário salva previsão
   forecast.is_persistent = TRUE
   
2. Usuário clica "delete" no SavedForecast
   POST /api/personalization/forecasts/saved/{id}
   
3. SavedForecast deletado
   
4. Sistema verifica: "Tem mais SavedForecast referenciando esta previsão?"
   - NÃO → is_persistent = FALSE
   - SIM → permanece TRUE
   
5. Próximo job de cleanup:
   - Se passou da data e is_persistent=FALSE → DELETADA
   - Se é_persistent=TRUE → PRESERVADA
```

### Cenário B: Mesma previsão salva por múltiplos usuários

```
Forecast #42 (2025-10-29)
    ↓
User 1 salva → SavedForecast(user=1, forecast=42)
    ↓
is_persistent = TRUE
    ↓
User 2 salva MESMA previsão → SavedForecast(user=2, forecast=42)
    ↓
is_persistent = TRUE (já estava)
    ↓
User 1 deleta → SavedForecast(user=1) removido
    ↓
Sistema verifica: "Tem mais refs?" → SIM (User 2)
    ↓
is_persistent = TRUE (não muda!)
    ↓
Previsão CONTINUA protegida ✅
```

### Cenário C: Previsão com "is_persistent" manual

Se um admin quisesse marcar uma previsão como persistente sem SavedForecast:

```sql
UPDATE forecasts 
SET is_persistent = TRUE 
WHERE id = 42;
```

Então mesmo que ninguém salve, continua no banco!

---

## Código: Como funciona a lógica

### Ao SALVAR uma previsão:

```python
async def create_saved_forecast(user_id: int, forecast_id: int, notes: str):
    saved = SavedForecast(
        user_id=user_id,
        forecast_id=forecast_id,
        notes=notes
    )
    
    # 🔑 SIDE EFFECT: protege a previsão original
    forecast = await session.get(Forecast, forecast_id)
    if forecast:
        forecast.is_persistent = True  # ← Marca como persistente
    
    session.add(saved)
    await session.flush()
    return saved
```

### Ao DELETAR uma previsão salva:

```python
async def delete_saved_forecast(saved_forecast_id: int) -> bool:
    saved = await session.get(SavedForecast, saved_forecast_id)
    if not saved:
        return False
    
    forecast_id = saved.forecast_id
    await session.delete(saved)  # Delete o SavedForecast
    await session.flush()
    
    # 🔑 LIMPEZA INTELIGENTE: só desprotege se não houver mais refs
    query = select(SavedForecast).where(
        SavedForecast.forecast_id == forecast_id
    )
    result = await session.execute(query)
    remaining = result.scalars().first()
    
    # Se ninguém mais está referenciando, desprotege
    if not remaining:
        forecast = await session.get(Forecast, forecast_id)
        if forecast:
            forecast.is_persistent = False  # ← Libera para cleanup
    
    return True
```

---

## Cleanup Job (Pseudocódigo)

Quando o job de limpeza de forecasts expirados executa:

```python
async def cleanup_expired_forecasts():
    # Busca todas as previsões expiradas
    expired = await session.execute(
        select(Forecast)
        .where(Forecast.valid_at < now())
        .where(Forecast.is_persistent == False)  # ← SÓ não-persistentes
    )
    
    # Delete apenas as não-persistentes
    for forecast in expired.scalars():
        await session.delete(forecast)
    
    await session.commit()
```

**Resultado**: Forecasts com `is_persistent=TRUE` são **IGNORADOS** pelo cleanup! 🛡️

---

## Tabela de Estados

| Situação | is_persistent | SavedForecast | Status na Expiração |
|----------|---------------|---------------|-------------------|
| Nova previsão | FALSE | Nenhum | ❌ Deletada |
| Salva por User 1 | TRUE | 1 ref | ✅ Preservada |
| Salva por Users 1,2 | TRUE | 2 refs | ✅ Preservada |
| User 1 deleta | FALSE* | 1 ref | ✅ Preservada (ainda salva) |
| Todos deletam | FALSE | 0 refs | ❌ Deletada |
| Admin marca manual | TRUE | 0 refs | ✅ Preservada (decisão admin) |

*Só muda para FALSE se for a ÚLTIMA referência

---

## REST API - Exemplos

### Salvar previsão (protege)
```bash
POST /api/personalization/forecasts/save
{
  "forecast_id": 42,
  "notes": "Condições perfeitas para meu nível!"
}

# Resposta:
{
  "id": 1,
  "user_id": 1,
  "forecast_id": 42,
  "notes": "Condições perfeitas para meu nível!",
  "created_at": "2025-10-29T18:00:00Z"
}

# EFEITO: forecast.is_persistent = TRUE ✅
```

### Listar previsões salvas
```bash
GET /api/personalization/forecasts/saved?user_id=1&limit=10

# Resposta:
{
  "total": 3,
  "limit": 10,
  "offset": 0,
  "items": [
    {
      "id": 1,
      "forecast_id": 42,
      "notes": "Ótimas ondas",
      "forecast": { ... }  # Dados completos da previsão
    }
  ]
}
```

### Deletar previsão salva (desprotege se for a última)
```bash
DELETE /api/personalization/forecasts/saved/1

# Resposta: 204 No Content

# EFEITO: 
# - SavedForecast #1 deletado
# - Se não houver outro SavedForecast para forecast #42:
#   forecast.is_persistent = FALSE
```

---

## Configuração (config.py)

```python
# Quantos dias manter forecasts não-persistentes
FORECAST_RETENTION_DAYS = 7

# Forecasts antigos são deletados por um background job
# MAS: aqueles com is_persistent=True são SEMPRE preservados
```

---

## ⚠️ Casos Especiais

### Caso 1: Forecast salvo, depois fonte de dados atualiza
```
Forecast original (2025-10-29): wave_height=1.8
    ↓
User salva com notas: "Ondas pequenas"
    ↓
is_persistent = TRUE (protegido)
    ↓
Fetch de dados atualiza para: wave_height=2.2
    ↓
SavedForecast CONTINUA referenciando a previsão original!
    ↓
✅ Dados históricos preservados
```

### Caso 2: Admin quer forçar delete de SavedForecast
```python
# Via código
await repo.delete_saved_forecast(saved_forecast_id=1)

# Via SQL (nuclear option)
DELETE FROM saved_forecasts WHERE id = 1;

# Se for a última ref, a previsão pode ser deletada no próximo cleanup
```

### Caso 3: Previsão muito importante (manual override)
```sql
-- Admin marca como permanente
UPDATE forecasts SET is_persistent = TRUE WHERE id = 42;

-- Agora NUNCA será deletada automaticamente
-- Mesmo que ninguém tenha salvo
```

---

## 🎯 Resumo Final

**Pergunta**: "Forecasts que passaram da data não serão mais apagados?"

**Resposta**:
- ❌ Forecasts **comuns** → SIM, serão apagados quando expirem
- ✅ Forecasts **salvos** → NÃO, nunca serão apagados automaticamente
- ✅ Forecasts **marcados manualmente** como persistentes → NÃO, nunca serão apagados

**Proteção Automática**: Salvando uma previsão via API garante preservação indefinida! 🛡️

