"""
Exemplos de Testes com Supabase Mock

Este módulo mostra como fazer testes unitários sem conectar ao Supabase real.

Estratégias:
1. Usar MockSupabaseProvider com factories (RECOMENDADO)
2. Mock com unittest.mock e injeção de dependência
3. Fixture pytest reutilizável
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

# Importar o que você quer testar
from app.services.supabase_client import SupabaseClient
from tests.conftest import (
    make_mock_beach,
    make_mock_forecast,
    make_mock_user,
    make_mock_user_preferences,
    MockSupabaseProvider,
)


# ============================================================================
# ESTRATÉGIA 1: MockSupabaseProvider com Factories (RECOMENDADO)
# ============================================================================

def test_get_beaches_with_provider():
    """Teste usando MockSupabaseProvider e factories"""
    
    # Criar provider com dados customizados
    provider = MockSupabaseProvider()
    
    # Usar o cliente em modo mock com provider
    client = SupabaseClient(use_mock=True, mock_provider=provider)
    
    # Testar
    beaches = provider.get_beaches()
    assert len(beaches) > 0
    assert beaches[0]["name"] is not None


def test_get_forecasts_with_provider():
    """Teste buscando previsões com provider"""
    
    provider = MockSupabaseProvider()
    
    # Buscar sem beach_id
    forecasts = provider.get_forecasts()
    assert len(forecasts) == 2
    
    # Buscar com beach_id
    forecasts = provider.get_forecasts(beach_id=1)
    assert len(forecasts) == 1
    assert forecasts[0]["beach_id"] == 1


def test_custom_beaches_with_factories():
    """Teste criando praias customizadas com factories"""
    
    # Usar factories para criar dados customizados
    custom_beaches = [
        make_mock_beach(beach_id=1, name="Praia da Costa da Caparica"),
        make_mock_beach(beach_id=2, name="Praia de Guincho"),
        make_mock_beach(beach_id=3, name="Praia de Ericeira", difficulty_level="expert"),
    ]
    
    # Criar provider com dados customizados
    provider = MockSupabaseProvider(beaches=custom_beaches)
    
    # Verificar
    assert len(provider.get_beaches()) == 3
    assert provider.get_beach(2)["name"] == "Praia de Guincho"
    assert provider.get_beach(3)["difficulty_level"] == "expert"


def test_add_data_dynamically_to_provider():
    """Teste adicionando dados dinamicamente ao provider"""
    
    provider = MockSupabaseProvider()
    
    # Adicionar praia
    new_beach = make_mock_beach(beach_id=99, name="Nova Praia")
    provider.add_beach(new_beach)
    
    assert provider.get_beach(99)["name"] == "Nova Praia"
    
    # Adicionar previsão
    new_forecast = make_mock_forecast(beach_id=99, forecast_id=99)
    provider.add_forecast(new_forecast)
    
    forecasts = provider.get_forecasts(beach_id=99)
    assert len(forecasts) == 1


# ============================================================================
# ESTRATÉGIA 2: Usando Fixtures (PARA TESTES REUTILIZÁVEIS)
# ============================================================================

def test_with_fixture(supabase_client_with_mock_provider):
    """Teste usando fixture com mock provider"""
    beaches = supabase_client_with_mock_provider.mock_provider.get_beaches()
    assert len(beaches) >= 1
    assert any(b["name"] for b in beaches)


def test_with_custom_provider_fixture(mock_supabase_provider):
    """Teste customizando o provider fixture"""
    provider = mock_supabase_provider
    
    # Adicionar dados customizados
    provider.add_beach(make_mock_beach(beach_id=10, name="Custom Beach"))
    provider.add_forecast(make_mock_forecast(beach_id=10))
    
    # Criar client com provider customizado
    client = SupabaseClient(use_mock=True, mock_provider=provider)
    
    assert provider.get_beach(10)["name"] == "Custom Beach"


# ============================================================================
# ESTRATÉGIA 3: Mock com Injeção de Dependência (PARA SERVICES)
# ============================================================================

class ForecastServiceForTesting:
    """Serviço de previsão para testes"""
    
    def __init__(self, supabase_client):
        self.supabase = supabase_client
    
    async def get_best_conditions(self, beach_id: int):
        """Retorna previsão com melhores condições"""
        forecasts = await self.supabase.get_forecasts(beach_id=beach_id)
        
        if not forecasts:
            return None
        
        # Ordenar por qualidade
        return max(forecasts, key=lambda f: f.get("wave_height", 0))


@pytest.fixture
def forecast_service_with_mock():
    """Service com cliente mockado injetado"""
    mock_client = MagicMock()
    mock_client.get_forecasts = AsyncMock(
        return_value=[
            {"id": 1, "wave_height": 1.5, "condition": "good"},
            {"id": 2, "wave_height": 2.5, "condition": "excellent"},
            {"id": 3, "wave_height": 0.8, "condition": "fair"},
        ]
    )
    
    return ForecastServiceForTesting(supabase_client=mock_client)


@pytest.mark.asyncio
async def test_service_with_injected_mock(forecast_service_with_mock):
    """Teste do serviço com dependência mockada"""
    best = await forecast_service_with_mock.get_best_conditions(beach_id=1)
    
    assert best is not None
    assert best["wave_height"] == 2.5
    assert best["condition"] == "excellent"


# ============================================================================
# ESTRATÉGIA 4: Mocking de Erros (TESTES DE RESILIÊNCIA)
# ============================================================================

@pytest.fixture
def mock_supabase_error():
    """Mock que simula erro do Supabase"""
    client = MagicMock()
    client.get_beaches.side_effect = Exception("Supabase connection failed")
    return client


def test_error_handling(mock_supabase_error):
    """Teste tratamento de erros"""
    with pytest.raises(Exception) as exc_info:
        mock_supabase_error.get_beaches()
    
    assert "Supabase connection failed" in str(exc_info.value)


# ============================================================================
# ESTRATÉGIA 5: Usando patch para substituir imports (AVANÇADO)
# ============================================================================

@patch('app.services.supabase_client.create_client')
def test_with_patch(mock_create_client):
    """Teste usando patch para substituir imports"""
    
    # Configurar o mock
    mock_client_instance = MagicMock()
    mock_create_client.return_value = mock_client_instance
    
    # Criar SupabaseClient (vai usar o mock)
    client = SupabaseClient(
        url="https://fake.supabase.co",
        key="fake-key"
    )
    
    # Verificar que create_client foi chamado
    mock_create_client.assert_called_once()


# ============================================================================
# EXEMPLO: TESTE DE INTEGRAÇÃO SIMULADA
# ============================================================================

def test_simulated_integration_flow():
    """Teste simulando fluxo de integração com provider"""
    
    # Criar provider com dados
    provider = MockSupabaseProvider()
    
    # Adicionar usuário e preferências
    user = make_mock_user(user_id="user-123", email="user@example.com")
    provider.add_user(user)
    provider.set_user_preferences(
        "user-123",
        make_mock_user_preferences(user_id="user-123")
    )
    
    # Simular fluxo
    fetched_user = provider.get_user("user-123")
    assert fetched_user["email"] == "user@example.com"
    
    prefs = provider.get_user_preferences("user-123")
    assert prefs["user_id"] == "user-123"
    assert "1" in prefs["favorite_beaches"]


# ============================================================================
# EXEMPLO: TESTES COM DADOS PARAMETRIZADOS
# ============================================================================

@pytest.mark.parametrize("beach_id,expected_name", [
    (1, "Praia 1"),
    (2, "Praia 2"),
    (3, "Praia 3"),
])
def test_create_beaches_with_factory(beach_id, expected_name):
    """Teste parametrizado de factories"""
    beach = make_mock_beach(beach_id=beach_id)
    assert beach["id"] == beach_id


@pytest.mark.parametrize("wave_height,condition", [
    (0.5, "flat"),
    (1.5, "good"),
    (2.5, "excellent"),
    (3.5, "big"),
])
def test_create_forecasts_with_factory(wave_height, condition):
    """Teste parametrizado de previsões"""
    forecast = make_mock_forecast(wave_height=wave_height)
    assert forecast["wave_height"] == wave_height


# ============================================================================
# DOCUMENTAÇÃO: COMO USAR AS FACTORIES E PROVIDERS
# ============================================================================

"""
EXEMPLO DE USO EM SEUS TESTES:

from tests.conftest import (
    make_mock_beach,
    make_mock_forecast,
    make_mock_user,
    MockSupabaseProvider,
    SupabaseClient,
)

# Opção 1: Usar factories diretamente
def test_com_factories():
    beach = make_mock_beach(beach_id=1, name="Minha Praia")
    forecast = make_mock_forecast(beach_id=1, wave_height=2.0)
    
    assert beach["name"] == "Minha Praia"
    assert forecast["wave_height"] == 2.0

# Opção 2: Usar provider para integração
def test_com_provider():
    provider = MockSupabaseProvider()
    provider.add_beach(make_mock_beach(beach_id=5))
    provider.add_forecast(make_mock_forecast(beach_id=5))
    
    assert provider.get_beach(5) is not None
    assert len(provider.get_forecasts(beach_id=5)) > 0

# Opção 3: Usar SupabaseClient em mock mode
async def test_com_supabase_client():
    provider = MockSupabaseProvider()
    client = SupabaseClient(use_mock=True, mock_provider=provider)
    
    beaches = await client.get_beaches()
    assert len(beaches) > 0

# Opção 4: Usar fixtures nos testes
def test_com_fixture(supabase_client_with_mock_provider):
    provider = supabase_client_with_mock_provider.mock_provider
    beaches = provider.get_beaches()
    assert len(beaches) > 0
"""
