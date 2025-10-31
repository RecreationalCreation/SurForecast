# Schema Refinement Proposal - SurForecast Database

**Data:** 31 de outubro de 2025

## Análise dos Comentários e Propostas de Alteração

Este documento consolida as observações no `changes.md` e propõe alterações para validação.

---

## 1. `user_profiles.preferred_wind_direction` → ENUM

### Comentário Original:
> "A utilidade desse campo é apenas para saber quem pratica sports que necessitam de muito vento ou não. Ou seja poderia ser estilo enum com opções windySports, notWindySports ou both"

### Proposta:
**Transformar em ENUM**: Substituir `TEXT` por um tipo ENUM mais semântico.

```sql
CREATE TYPE sport_wind_preference AS ENUM ('windy_sports', 'non_windy_sports', 'both');

-- Alterar coluna em user_profiles:
preferred_wind_preference sport_wind_preference DEFAULT 'both'
```

**Benefícios:**
- Melhor integridade de dados
- Queries mais eficientes
- Semântica mais clara

---

## 2. `user_profiles.preferred_time_window` → REMOVER

### Comentário Original:
> "Esse campo pode ser retirado!"

### Proposta:
**Remover a coluna** `preferred_time_window` da tabela `user_profiles`.

**Justificativa:**
- Campo não documentado
- Sem uso aparente no código
- Simplifica o schema

---

## 3. `forecasts.swell_direction` e `forecasts.swell_height` → REMOVER

### Comentário Original:
> "pode ser retirado"

### Proposta:
**Remover as colunas** `swell_direction` e `swell_height` da tabela `forecasts`.

**Justificativa:**
- Redundância com `wave_height` e `wave_direction`
- Simplifica dados retornados da API
- Fonte de dados (stormglass) pode fornecer um ou outro

---

## 4. `user_preferences` TABLE → REMOVER COMPLETAMENTE

### Comentário Original:
> "Essa tabela toda não faz sentido agora"

### Proposta:
**Remover a tabela inteira** `user_preferences`.

**Justificativa:**
- Funcionalidades duplicadas em `user_profiles`
- `favorite_beaches`, `preferred_conditions` podem ser armazenados em `user_profiles` como JSONB
- Simplifica o modelo de dados
- Reduz triggers desnecessários

**Alternativa (se manter):**
Mesclar `user_preferences` com `user_profiles` em uma única tabela de perfil.

---

## 5. TRIGGERS → MANTER COM DOCUMENTAÇÃO

### Comentário Original:
> "Dont understand what are these triggers for"

### Proposta:
**Manter triggers, adicionar documentação clara.**

**Função:**
Os triggers `update_updated_at_column()` atualizam automaticamente o campo `updated_at` sempre que um registro é modificado. Isso garante que o timestamp de modificação seja sempre preciso sem necessidade de lógica na aplicação.

```sql
-- EXPLANATION: Auto-update timestamp on record modifications
-- Ensures data integrity and provides audit trail capability
```

**Benefícios:**
- Auditoria automática
- Consistência de dados
- Sem overhead na aplicação

---

## 6. `forecasts_with_beach` VIEW → REMOVER

### Comentário Original:
> "não necessario"

### Proposta:
**Remover a VIEW** `forecasts_with_beach`.

**Justificativa:**
- Join simples facilmente implementado na aplicação
- Reduz complexidade do schema
- Query pode ser feita quando necessário

---

## 7. ROW LEVEL SECURITY (RLS) → REVISAR

### Observação:
As políticas RLS estão parcialmente implementadas.

### Proposta:
**Adicionar ou revisar políticas para:**
- `user_profiles`: Usuários só veem seu próprio perfil
- `saved_forecasts`: Usuários só veem suas próprias previsões salvas
- `chat_messages`: Usuários só veem suas próprias mensagens

```sql
CREATE POLICY "Users can view own profiles"
    ON user_profiles FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can update own profiles"
    ON user_profiles FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can only see own saved forecasts"
    ON saved_forecasts FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can only see own chat messages"
    ON chat_messages FOR SELECT
    USING (auth.uid() = user_id);
```

---

## Resumo das Alterações Propostas

| Alteração | Tipo | Prioridade |
|-----------|------|-----------|
| `preferred_wind_direction` → ENUM | Modificação | Alta |
| Remover `preferred_time_window` | Remoção | Alta |
| Remover `swell_direction`, `swell_height` | Remoção | Alta |
| Remover `user_preferences` table | Remoção | Alta |
| Documentar triggers | Documentação | Média |
| Remover `forecasts_with_beach` view | Remoção | Média |
| Completar RLS policies | Adição | Alta |

---

## Próximos Passos

1. ✅ Validação das propostas pelo usuário
2. ⏳ Implementação das alterações aprovadas
3. ⏳ Geração do novo schema SQL
4. ⏳ Migração para Supabase

