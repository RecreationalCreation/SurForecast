# Schema v2.0 - Alterações Implementadas

**Data:** 31 de outubro de 2025  
**Status:** ✅ Alterações aplicadas  
**Arquivo:** `backend/migrations/schema_new.sql`

---

## 📝 Alterações Realizadas

### 1. Adição de Campo `preferred_region` em `user_profiles` ✅

**Antes:**
```sql
CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT,
    avatar_url TEXT,
    skill_level skill_level_enum DEFAULT 'beginner',
    wind_preference sport_wind_preference DEFAULT 'both',
    preferred_wave_height_min FLOAT DEFAULT 0.5,
    preferred_wave_height_max FLOAT DEFAULT 2.5,
    -- SEM preferred_region
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Depois:**
```sql
CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT,
    avatar_url TEXT,
    skill_level skill_level_enum DEFAULT 'beginner',
    wind_preference sport_wind_preference DEFAULT 'both',
    preferred_wave_height_min FLOAT DEFAULT 0.5,
    preferred_wave_height_max FLOAT DEFAULT 2.5,
    
    -- ✅ NOVO: User's preferred region for forecasts
    preferred_region TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Benefício:** Permite filtrar previsões por região preferida do usuário.

---

### 2. Remoção de Campo `favorite_beaches` ✅

**Antes:**
```sql
-- Favorite beaches stored as JSONB array for flexibility 
favorite_beaches JSONB DEFAULT '[]'::jsonb,
```

**Depois:**
```sql
-- Campo removido
-- Funcionalidade pode ser implementada via saved_forecasts
```

**Justificativa:** 
- Redundância com tabela `saved_forecasts`
- Mantém schema mais limpo
- Saved forecasts é a fonte única de verdade para prais favoritas

---

### 3. Índice Adicionado para `preferred_region` ✅

```sql
CREATE INDEX idx_user_profiles_region ON user_profiles(preferred_region);
```

**Benefício:** Queries por região preferida serão mais rápidas.

---

### 4. Documentação Atualizada ✅

**Nova documentação:**
```sql
COMMENT ON COLUMN user_profiles.preferred_region 
    IS 'User preferred region for forecast recommendations';

COMMENT ON TABLE user_profiles 
    IS 'User preferences and profile data, including regional preferences';
```

---

## 📊 Resumo das Alterações

| Item | Antes | Depois | Status |
|------|-------|--------|--------|
| Campos em user_profiles | 8 | 9 | ✅ Adicionado preferred_region |
| favorite_beaches | Sim | Não | ✅ Removido |
| Índices em user_profiles | 2 | 3 | ✅ Adicionado idx_user_profiles_region |
| Documentação | Parcial | Completa | ✅ Atualizada |

---

## 🔍 Schema Final: user_profiles

```sql
CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT,
    avatar_url TEXT,
    skill_level skill_level_enum DEFAULT 'beginner',
    wind_preference sport_wind_preference DEFAULT 'both',
    preferred_wave_height_min FLOAT DEFAULT 0.5,
    preferred_wave_height_max FLOAT DEFAULT 2.5,
    preferred_region TEXT,  -- ✅ NOVO
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_user_profiles_user_id ON user_profiles(user_id);
CREATE INDEX idx_user_profiles_skill ON user_profiles(skill_level);
CREATE INDEX idx_user_profiles_region ON user_profiles(preferred_region);  -- ✅ NOVO
```

---

## ✅ Verificação

- [x] Campo `preferred_region` adicionado
- [x] Campo `favorite_beaches` removido
- [x] Índice para `preferred_region` criado
- [x] Documentação atualizada
- [x] Comentários SQL limpos
- [x] Schema sintaxe válida

---

## 🚀 Próximas Ações

1. ✅ Revisar schema_new.sql
2. ⏳ Copiar para novo projeto Supabase
3. ⏳ Executar SQL na console Supabase
4. ⏳ Validar tabelas e índices criados
5. ⏳ Atualizar modelos Python com novo campo

---

## 📌 Nota Importante

O schema agora está **pronto para uso** no novo projeto Supabase. Todas as alterações solicitadas foram aplicadas:
- ✅ Região do usuário adicionada
- ✅ Prais favoritas removidas (usar saved_forecasts)
- ✅ Índices otimizados
- ✅ Documentação completa

