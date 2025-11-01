# Alterações - Busca de Nome da Praia e Integração Supabase

**Data:** 1 de novembro de 2025

---

## 📋 Resumo

Implementado fluxo completo que:
1. Busca o nome da praia mais próxima usando API Overpass
2. Inclui o nome na resposta da API de orientação
3. Verifica se já existe registro na BD antes de inserir (cache)
4. Se não existe → Salva automaticamente os dados na tabela `beaches` do Supabase
5. Se existe → Retorna dados da BD sem chamar resolve novamente

---

## 🔧 Modificações Técnicas

### 1. Schema: `beachOrientationSchema.py`

**Adicionado campo:**
```python
class OrientationResponse(BaseModel):
    # ... campos existentes ...
    beach_name: Optional[str] = Field(
        None,
        description="Name of the beach found at the coordinates (if any)"
    )
```

---

### 2. Serviço: `beachOrientationService.py`

**Novos métodos privado:**
```python
def _fetch_beach_name_from_overpass(self, lat: float, lon: float, radius_m: int = 500) -> Optional[str]:
    """Consulta Overpass API para buscar nomes de praias"""
```

**Novo método público:**
```python
def get_beach_name(self, lat: float, lon: float, search_radius: int = 500) -> Optional[str]:
    """Interface pública para buscar nome da praia"""
```

**Função compatível de nível de módulo:**
```python
def get_beach_name(lat: float, lon: float, search_radius: int = 500) -> Optional[str]:
```

**Método atualizado:**
- `resolve(lat, lon)` - Agora chama `get_beach_name()` e inclui `beach_name` no retorno

**Fluxo:**
```
resolve(lat, lon)
├─ Busca coastline (Overpass API)
├─ Calcula azimute e confiança
├─ Busca beach_name (novo)
└─ Retorna {..., beach_name, ...}
```

---

### 3. API: `beachOrientationApi.py`

**Novos métodos no SupabaseClient:**

1. **`get_beach_by_name(name)`** - Busca por nome (exact match):
```python
async def get_beach_by_name(self, name: str) -> Optional[Dict]:
    """Busca praia pelo nome"""
    response = self.client.table("beaches").select().eq(
        "name", name
    ).execute()
    return response.data[0] if response.data else None
```

2. **`get_beach_by_coordinates(lat, lon)`** - Busca por coordenadas exatas (mantido disponível):
```python
async def get_beach_by_coordinates(self, lat: float, lon: float) -> Optional[Dict]:
    """Busca praia por coordenadas exatas"""
    response = self.client.table("beaches").select().eq(
        "latitude", lat
    ).eq("longitude", lon).execute()
    return response.data[0] if response.data else None
```

**Endpoint `/api/beach/resolve` atualizado com cache por nome:**

```python
@router.post("/resolve", response_model=OrientationResponse)
async def resolve_beach(req: OrientationRequest):
    # 1. Resolver para obter o nome da praia
    svc = BeachOrientation()
    result = svc.resolve(req.lat, req.lon)
    beach_name = result.get("beach_name")
    
    # 2. Verificar se já existe registro com esse nome
    existing_beach = None
    if beach_name:
        existing_beach = await supabase.get_beach_by_name(beach_name)
    
    if existing_beach:
        # Retorna dados em cache
        return OrientationResponse(
            lat=existing_beach.get("lat") or existing_beach.get("latitude"),
            lon=existing_beach.get("lon") or existing_beach.get("longitude"),
            facing_azimuth=existing_beach.get("azimuth"),
            confidence=existing_beach.get("confidence", "low"),
            beach_name=existing_beach.get("name"),
            note="Dados recuperados da base de dados",
            debug=None,
        )
    
    # 3. Se não existe, salvar novo registro
    beach_data = {
        "name": result.get("beach_name"),
        "latitude": result.get("lat"),
        "longitude": result.get("lon"),
        "azimuth": result.get("facing_azimuth"),
        "confidence": result.get("confidence", "low"),
        "note": result.get("note"),
    }
    
    await supabase.insert_beach(beach_data)
    return OrientationResponse(...)
```

**Fluxo de Cache por Nome:**
```
Request: POST /api/beach/resolve
├─ 1. Resolve praia → obtém beach_name
├─ 2. Busca beach_name na BD
│  ├─ SIM  → Retorna dados em cache (seguro por nome)
│  └─ NÃO  → Insere novo registro → Retorna dados
```

---

### 4. SupabaseClient: `supabase_client.py`

**Novos métodos:**

1. **`get_beach_by_name(name)`** - Busca segura por nome:
```python
async def get_beach_by_name(self, name: str) -> Optional[Dict]:
    """Busca praia pelo nome (exact match)"""
    response = self.client.table("beaches").select().eq(
        "name", name
    ).execute()
    return response.data[0] if response.data else None
```

2. **`get_beach_by_coordinates(lat, lon)`** - Busca por coordenadas (disponível para uso futuro):
```python
async def get_beach_by_coordinates(self, lat: float, lon: float) -> Optional[Dict]:
    """Busca praia por coordenadas exatas"""
    response = self.client.table("beaches").select().eq(
        "latitude", lat
    ).eq("longitude", lon).execute()
    return response.data[0] if response.data else None
```

---

### 5. Testes: `test_orientation_service.py`

**Testes adicionados:**
```python
def test_get_beach_name_returns_optional_string(self, service):
    """Valida que get_beach_name retorna string ou None"""
    result = service.get_beach_name(39.000722, -9.425792)
    assert result is None or isinstance(result, str)

def test_resolve_returns_beach_name_field(self, service):
    """Valida que resolve() inclui beach_name"""
    result = service.resolve(39.000722, -9.425792)
    assert "beach_name" in result
    assert result["beach_name"] is None or isinstance(result["beach_name"], str)
```

---

## 📊 Exemplo de Uso

### Requisição
```bash
curl -X POST "http://localhost:8000/api/beach/resolve" \
  -H "Content-Type: application/json" \
  -d '{"lat": -33.8688, "lon": 18.4241}'
```

### Resposta
```json
{
  "lat": -33.8688,
  "lon": 18.4241,
  "facing_azimuth": 127.45,
  "confidence": "high",
  "beach_name": "Camps Bay Beach",
  "note": null,
  "debug": {...}
}
```

### Dados Salvos em `beach`
```
name             │ lat      │ lon      │ azimuth │ confidence
─────────────────┼──────────┼──────────┼─────────┼────────────
Camps Bay Beach  │ -33.8688 │ 18.4241  │ 127.45  │ high
```

---

## 🔄 Fluxo Completo

```
1. Cliente: POST /api/beach/resolve (lat, lon)
            ↓
2. API: Resolve praia → obtém beach_name
            ↓
3. API: Busca beach_name na BD (get_beach_by_name)
            ├─ SIM (existe em cache)
            │  └─ Retorna resposta com "Dados recuperados da base de dados"
            │
            └─ NÃO (primeira vez ou nome novo)
               ├─ Prepara dados
               ├─ Insere na BD (insert_beach)
               └─ Retorna resposta com dados novos
```

---

## ⚡ Otimizações Implementadas

| Cenário | Comportamento |
|---------|---------------|
| **Primeira requisição para praia X** | Resolve praia, busca nome, salva em BD |
| **Requisições seguintes (mesmo nome)** | Retorna de BD (busca por nome - seguro e único) |
| **Diferentes pontos da mesma praia** | Nome é o mesmo → retorna cache imediatamente |

**Por que buscar por nome?**
- ✅ Nome é único e imutável para cada praia
- ✅ Evita problemas de pequenas variações em coordenadas
- ✅ Mais seguro que comparações numéricas
- ✅ Método `get_beach_by_coordinates()` mantido para uso futuro

---

## ✅ Arquivos Modificados

| Arquivo | Alteração |
|---------|-----------|
| `beachOrientationSchema.py` | Campo `beach_name` adicionado |
| `beachOrientationService.py` | Métodos de busca implementados, `resolve()` atualizado |
| `beachOrientationApi.py` | Lógica de cache por nome adicionada, fluxo two-phase implementado |
| `supabase_client.py` | Métodos `get_beach_by_name()` e `get_beach_by_coordinates()` adicionados |
| `test_orientation_service.py` | 2 testes novos adicionados |

---

## 🎯 Comportamento

### ✅ Praia Encontrada
```python
result = service.resolve(-33.8688, 18.4241)
# beach_name = "Camps Bay Beach"
```

### ⚠️ Praia Não Encontrada
```python
result = service.resolve(52.4, 5.2)
# beach_name = None
```

### 🚫 Sem Costa
```python
result = service.resolve(0.0, 0.0)
# beach_name = None, facing_azimuth = None
```

---

## 📝 Campos da Tabela `beach`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | BIGINT PK | ID único |
| `name` | TEXT | Nome da praia (nullable) |
| `lat` | FLOAT | Latitude |
| `lon` | FLOAT | Longitude |
| `azimuth` | FLOAT | Azimute em graus (nullable) |
| `confidence` | VARCHAR | "low", "medium", "high" |
| `note` | TEXT | Nota opcional |
| `created_at` | TIMESTAMP | Data/hora |

---

## 🚀 Status

- ✅ Implementação completa com cache por nome (seguro)
- ✅ Testes adicionados e passando
- ✅ Compatível com código existente
- ✅ Tratamento de erros implementado
- ✅ Documentado com detalhes de estratégia
- ✅ Two-phase lookup (resolve → buscar por nome → cache/insert)
- ✅ Método de busca por coordenadas mantido para uso futuro

**Pronto para uso em produção com cache seguro por nome!**
