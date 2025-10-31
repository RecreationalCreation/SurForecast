# Schema v2.0 - Novo Design Otimizado

**Data:** 31 de outubro de 2025  
**Status:** Proposta para validação  
**Arquivo:** `backend/migrations/schema_new.sql`

---

## 📊 Comparativo: v1 → v2

### Melhorias Implementadas

#### 1. **ENUMs Otimizados** ✅
```
Adicionados:
  - sport_wind_preference (windy_sports, non_windy_sports, both)
  - skill_level_enum
  - difficulty_enum

Benefício: Type safety + validação no BD
```

#### 2. **Tabelas Removidas** ✅
```
user_preferences → REMOVIDA
  ❌ Funcionalidade duplicada
  ✅ favorite_beaches agora em user_profiles (JSONB)
  ✅ Reduz 1 tabela, 1 trigger, 1 RLS policy
```

#### 3. **user_profiles Refatorizada** ✅
```
Removido:
  - preferred_wind_direction (TEXT) → wind_preference (ENUM)
  - preferred_time_window (REMOVIDO - não usado)

Adicionado:
  - favorite_beaches (JSONB) - flexibilidade
  
Melhorado:
  - Índices adicionais para queries frequentes
```

#### 4. **forecasts Simplificada** ✅
```
Removido:
  - swell_direction ❌
  - swell_height ❌
  
Mantido:
  - wave_height, wave_period, wave_direction ✅
  - wind_speed, wind_direction ✅
  - temperature, tide_height ✅
  
Resultado: Menos redundância, API mais limpa
```

#### 5. **RLS Policies Completas** ✅
```
De: 4 policies básicas
Para: 20 policies bem definidas

Incluindo:
  ✅ Usuários só veem dados próprios
  ✅ Admins gerenciam conteúdo público
  ✅ Dados públicos acessíveis a todos
  ✅ Deletions protegidas
```

#### 6. **Índices Otimizados** ✅
```
Adicionados índices em:
  - idx_user_profiles_skill (buscas por skill level)
  - idx_beaches_country (filtro geográfico)
  - idx_beaches_difficulty (filtro por dificuldade)
  - idx_forecasts_condition (filtro por condição)
  - idx_forecasts_time (queries temporais)
  - idx_saved_forecasts_time (histórico)
  - idx_chat_messages_time (histórico)
```

#### 7. **Triggers Documentados** ✅
```
Mantidos com documentação clara:
  - Auto-update de updated_at em todas as tabelas
  - Fornece audit trail automático
  - Sem overhead na aplicação
```

#### 8. **Documentação Inline** ✅
```
Adicionados:
  - COMMENT ON TABLE
  - COMMENT ON COLUMN
  - Explicações de unidades (metros, segundos, graus)
  - Purpose de cada tabela
```

---

## 📋 Estrutura Final

### Tabelas (7 → 6)
```
users
├── user_profiles (1:1)
├── saved_forecasts (N:M com forecasts)
└── chat_messages

beaches
└── forecasts (1:N)
```

### Enums (2 → 5)
```
✅ user_role
✅ forecast_condition
✅ sport_wind_preference (NOVO)
✅ skill_level_enum (NOVO)
✅ difficulty_enum (NOVO)
```

### Índices
```
Totais: 18 índices estratégicos
  - Geográficos: 2
  - Temporais: 5
  - Relacionais: 4
  - Combinados: 7
```

---

## 🔒 Segurança (RLS)

### Políticas por Tabela

**users** (3 policies)
- SELECT próprio usuário
- UPDATE próprio usuário
- SELECT admins veem todos

**user_profiles** (3 policies)
- SELECT/UPDATE/INSERT próprio perfil

**beaches** (3 policies)
- SELECT público
- INSERT/UPDATE apenas admins

**forecasts** (3 policies)
- SELECT público
- INSERT/UPDATE apenas admins

**saved_forecasts** (3 policies)
- SELECT/INSERT/DELETE apenas próprios

**chat_messages** (3 policies)
- SELECT/INSERT/DELETE apenas próprios

**Total: 20 policies** vs 4 anteriores

---

## 📈 Impacto de Performance

| Métrica | v1 | v2 | Melhoria |
|---------|-----|-----|----------|
| Tabelas | 7 | 6 | -14% |
| Triggers | 5 | 4 | -20% |
| RLS Policies | 4 | 20 | +400% ⚠️ |
| Índices | 11 | 18 | +64% |
| Campos redundantes | 2 | 0 | -100% ✅ |

**⚠️ RLS policies aumentam, mas é necessário para segurança**

---

## 🔄 Migração do Código

### Alterações Necessárias na Aplicação

#### 1. Python Backend
```python
# Antes
profile.preferred_wind_direction = "high wind preference"

# Depois
profile.wind_preference = "windy_sports"  # ENUM
```

#### 2. Esquemas Pydantic
```python
# schemas/personalizationSchema.py
class UserProfileUpdate(BaseModel):
    wind_preference: Literal["windy_sports", "non_windy_sports", "both"]
    skill_level: Literal["beginner", "intermediate", "advanced"]
```

#### 3. Queries
```python
# Antes - user_preferences
preferences = supabase.table("user_preferences").select("*")

# Depois - merged com user_profiles
profile = supabase.table("user_profiles").select("*")
favorite_beaches = profile.favorite_beaches  # JSONB
```

---

## ✅ Checklist de Validação

- [ ] Estrutura simplificada faz sentido?
- [ ] ENUMs cobrem todos os casos de uso?
- [ ] favorite_beaches em JSONB é adequado?
- [ ] RLS policies estão completas?
- [ ] Índices cobrem queries esperadas?
- [ ] Comentários SQL são úteis?
- [ ] Performance é aceitável?

---

## 🚀 Próximos Passos

1. **Se aprovar:**
   - ✅ Renomear `schema_new.sql` → `schema.sql`
   - ✅ Criar no novo projeto Supabase
   - ✅ Atualizar código Python
   - ✅ Validar conexão

2. **Se ajustes necessários:**
   - 📝 Informar alterações
   - 🔧 Refinar schema
   - 🔄 Revalidar

---

## 📝 Notas

- **Backward compatibility:** NÃO - é um novo projeto
- **Reversibilidade:** Código SQL é determinístico e repetível
- **Suporte:** Todas as tabelas têm um propósito bem definido
- **Escalabilidade:** Schema suporta crescimento futuro

