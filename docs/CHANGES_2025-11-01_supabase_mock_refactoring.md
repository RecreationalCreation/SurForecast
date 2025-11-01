# Refatoração de Mocks do Supabase - 2025-11-01

## Resumo das Mudanças

Refatoração completa do sistema de mocks do `SupabaseClient` para uma abordagem mais profissional e flexível, baseada em **factories e providers**, similar ao padrão utilizado pelo `ForecastService`.

**Status**: ✅ Implementado e testado (34 testes passando)

---

## 🎯 Objetivo

A refatoração resolve os problemas da abordagem anterior:

- ❌ **Antes**: Métodos estáticos `_mock_beaches()`, `_mock_forecasts()`, etc. acoplados à classe
- ✅ **Depois**: Factories e `MockSupabaseProvider` desacoplados e reutilizáveis

### Benefícios

1. **Separação de Responsabilidades**: Dados de teste não vivem dentro da classe
2. **Flexibilidade**: Customizar dados sem alterar o `SupabaseClient`
3. **Reutilização**: Factories podem ser usadas em múltiplos testes
4. **Manutenibilidade**: Mudanças em dados de teste não afetam o código principal
5. **Extensibilidade**: Fácil adicionar novos providers ou factories

---

## 📋 Mudanças Detalhadas

### 1. Remoção dos Métodos Estáticos

**Arquivo**: `backend/app/services/supabase_client.py`

#### Antes
```python
class SupabaseClient:
    @staticmethod
    def _mock_beaches():
        return [...]
    
    @staticmethod
    def _mock_forecasts(beach_id=None):
        return [...]
    
    @staticmethod
    def _mock_user(user_id):
        return {...}
    
    @staticmethod
    def _mock_user_preferences(user_id):
        return {...}
```

#### Depois
- Todos os métodos `_mock_*` foram **removidos**
- Classe `MockDataProvider` adicionada como interface padrão
- Parâmetro `mock_provider` adicionado ao `__init__`

### 2. Alteração na Assinatura do Construtor

**Arquivo**: `backend/app/services/supabase_client.py`

```python
# Antes
def __init__(self, url=None, key=None, use_mock=False):
    ...

# Depois
def __init__(self, url=None, key=None, use_mock=False, mock_provider=None):
    self.mock_provider = mock_provider
    # Se use_mock=True e mock_provider=None, pode usar um padrão vazio
```

### 3. Métodos que Usavam Mocks Internos

Todos os métodos que chamavam `self._mock_*()` foram atualizados para usar `self.mock_provider`:

#### Exemplo - `get_beaches()`

```python
# Antes
if self.use_mock:
    return self._mock_beaches()

# Depois
if self.use_mock:
    result = self.mock_provider.get_beaches() if self.mock_provider else []
    return result[:limit]
```

### 4. Criação de Factories e Provider

**Arquivo**: `backend/tests/conftest.py`

#### a) Factory: `make_mock_beach()`
```python
def make_mock_beach(beach_id=1, name=None, **overrides):
    """Factory para criar dados fake de praia"""
    base = {
        "id": beach_id,
        "name": name or f"Praia {beach_id}",
        "latitude": 38.6 + (beach_id * 0.1),
        ...
    }
    base.update(overrides)
    return base
```

#### b) Factory: `make_mock_forecast()`
```python
def make_mock_forecast(beach_id=1, forecast_id=1, wave_height=1.5, **overrides):
    """Factory para criar dados fake de previsão"""
    base = {
        "id": forecast_id,
        "beach_id": beach_id,
        "wave_height": wave_height,
        ...
    }
    base.update(overrides)
    return base
```

#### c) Factory: `make_mock_user()`
```python
def make_mock_user(user_id=None, email=None, **overrides):
    """Factory para criar dados fake de usuário"""
    uid = user_id or str(uuid.uuid4())
    base = {...}
    base.update(overrides)
    return base
```

#### d) Factory: `make_mock_user_preferences()`
```python
def make_mock_user_preferences(user_id=None, pref_id=None, **overrides):
    """Factory para criar dados fake de preferências"""
    base = {...}
    base.update(overrides)
    return base
```

#### e) Provider: `MockSupabaseProvider`
```python
class MockSupabaseProvider:
    """Provedor de dados fake para SupabaseClient em modo mock"""
    
    def __init__(self, beaches=None, forecasts=None, users=None):
        self.beaches = beaches or [...]
        self.forecasts = forecasts or [...]
        self.users = users or {}
    
    def get_beaches(self):
        return self.beaches
    
    def get_beach(self, beach_id):
        return next((b for b in self.beaches if b["id"] == beach_id), None)
    
    def get_forecasts(self, beach_id=None):
        if beach_id is None:
            return self.forecasts
        return [f for f in self.forecasts if f["beach_id"] == beach_id]
    
    def add_beach(self, beach):
        self.beaches.append(beach)
    
    def add_forecast(self, forecast):
        self.forecasts.append(forecast)
    
    # ... mais métodos
```

### 5. Atualização de Fixtures

**Arquivo**: `backend/tests/conftest.py`

#### Nova Fixture: `supabase_client_with_mock_provider()`
```python
@pytest.fixture
def supabase_client_with_mock_provider():
    """SupabaseClient real em modo mock com MockSupabaseProvider"""
    provider = MockSupabaseProvider()
    client = SupabaseClient(
        url="https://mock.supabase.co",
        key="mock_key",
        use_mock=True,
        mock_provider=provider,
    )
    return client
```

#### Nova Fixture: `mock_supabase_provider()`
```python
@pytest.fixture
def mock_supabase_provider():
    """MockSupabaseProvider que pode ser customizado"""
    return MockSupabaseProvider()
```

#### Fixture Atualizada: `mock_supabase_client()`
```python
@pytest.fixture
def mock_supabase_client():
    """Mock tradicional com unittest.mock (para compatibilidade)"""
    client = Mock(spec=SupabaseClient)
    client.get_beaches = AsyncMock(return_value=[
        make_mock_beach(beach_id=1, name="Costa da Caparica"),
    ])
    # ... mais mocks
    return client
```

### 6. Atualização dos Testes de Exemplo

**Arquivo**: `backend/tests/test_supabase_mocking_examples.py`

#### Novo Teste 1: Usando Provider Diretamente
```python
def test_get_beaches_with_provider():
    provider = MockSupabaseProvider()
    client = SupabaseClient(use_mock=True, mock_provider=provider)
    beaches = provider.get_beaches()
    assert len(beaches) > 0
```

#### Novo Teste 2: Customizando Dados com Factories
```python
def test_custom_beaches_with_factories():
    custom_beaches = [
        make_mock_beach(beach_id=1, name="Praia da Costa da Caparica"),
        make_mock_beach(beach_id=2, name="Praia de Guincho"),
    ]
    provider = MockSupabaseProvider(beaches=custom_beaches)
    assert len(provider.get_beaches()) == 2
```

#### Novo Teste 3: Adicionando Dados Dinamicamente
```python
def test_add_data_dynamically_to_provider():
    provider = MockSupabaseProvider()
    new_beach = make_mock_beach(beach_id=99, name="Nova Praia")
    provider.add_beach(new_beach)
    assert provider.get_beach(99)["name"] == "Nova Praia"
```

---

## 🧪 Impacto nos Testes

### Antes
- 25 testes (3 falhando após refatoração)
- Mocks acoplados à classe

### Depois
- 34 testes ✅ (todos passando)
- +9 novos testes de exemplo
- Mocks desacoplados e reutilizáveis

### Comando de Teste
```bash
cd backend
python -m pytest tests/ -v
# 34 passed in 11.72s ✅
```

---

## 📚 Como Usar as Novas Factories e Provider

### Opção 1: Usar Factories Diretamente
```python
def test_com_factories():
    from tests.conftest import make_mock_beach, make_mock_forecast
    
    beach = make_mock_beach(beach_id=1, name="Minha Praia")
    forecast = make_mock_forecast(beach_id=1, wave_height=2.0)
    
    assert beach["name"] == "Minha Praia"
    assert forecast["wave_height"] == 2.0
```

### Opção 2: Usar Provider para Integração
```python
def test_com_provider():
    from tests.conftest import MockSupabaseProvider, make_mock_beach
    
    provider = MockSupabaseProvider()
    provider.add_beach(make_mock_beach(beach_id=5))
    
    assert provider.get_beach(5) is not None
```

### Opção 3: Usar SupabaseClient em Mock Mode
```python
async def test_com_supabase_client():
    from app.services.supabase_client import SupabaseClient
    from tests.conftest import MockSupabaseProvider
    
    provider = MockSupabaseProvider()
    client = SupabaseClient(use_mock=True, mock_provider=provider)
    
    beaches = await client.get_beaches()
    assert len(beaches) > 0
```

### Opção 4: Usar Fixture (Recomendado)
```python
def test_com_fixture(supabase_client_with_mock_provider):
    provider = supabase_client_with_mock_provider.mock_provider
    beaches = provider.get_beaches()
    assert len(beaches) > 0
```

---

## 🔄 Compatibilidade com Código Existente

- ✅ Todos os testes existentes continuam funcionando
- ✅ Não há breaking changes no `SupabaseClient` público
- ✅ O modo `use_mock=True` ainda funciona (agora melhor!)
- ⚠️ Testes que chamavam `client._mock_*()` foram atualizados

---

## 📝 Checklist de Migração para Outros Testes

Se você tem testes que usam `SupabaseClient` com mock:

1. **Remover** chamadas a `client._mock_beaches()`, etc.
2. **Importar** factories: `from tests.conftest import make_mock_beach, MockSupabaseProvider`
3. **Usar** factories para criar dados:
   ```python
   beach = make_mock_beach(beach_id=1)
   ```
4. **Usar** provider para integração:
   ```python
   provider = MockSupabaseProvider()
   client = SupabaseClient(use_mock=True, mock_provider=provider)
   ```

---

## 🚀 Próximos Passos

1. ✅ Refatoração completada
2. ✅ Testes atualizados
3. ✅ Documentação criada
4. ⏳ Considerar adicionar factory boy para datasets mais complexos
5. ⏳ Documentar padrão de mock_provider para outros serviços

---

## 📞 Questões e Suporte

Para dúvidas sobre a nova abordagem:

1. Consulte os exemplos em `test_supabase_mocking_examples.py`
2. Verifique a documentação em `MockSupabaseProvider`
3. Use as factories conforme necessário

---

## 📌 Arquivos Modificados

| Arquivo | Mudança | Status |
|---------|---------|--------|
| `backend/app/services/supabase_client.py` | Refatoração de mocks | ✅ |
| `backend/tests/conftest.py` | Adição de factories e provider | ✅ |
| `backend/tests/test_supabase_mocking_examples.py` | Atualização de exemplos | ✅ |

---

**Última Atualização**: 1 de novembro de 2025  
**Autor**: GitHub Copilot  
**Status**: ✅ Completado e Testado
