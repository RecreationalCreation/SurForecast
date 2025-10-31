"""
Exemplos de Testes com Supabase Mock

Este módulo mostra como fazer testes unitários sem conectar ao Supabase real.

Três estratégias:
1. Mock simples com unittest.mock
2. Mock com injeção de dependência
3. Fixture pytest reutilizável
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

# Importar o que você quer testar
from app.services.supabase_client import SupabaseClient


# ============================================================================
# ESTRATÉGIA 1: Mock Simples com unittest.mock
# ============================================================================

def test_get_beaches_with_simple_mock():
    """Teste simples mockando Supabase Client"""
    
    # Criar um mock do Supabase
    mock_supabase = MagicMock()
    mock_supabase.table.return_value.select.return_value.limit.return_value.execute.return_value = MagicMock(
        data=[
            {
                "id": 1,
                "name": "Praia da Costa da Caparica",
                "latitude": 38.6,
                "longitude": -9.2,
                "orientation": 90.0,
            }
        ],
        error=None
    )
    
    # Usar o cliente em modo mock
    client = SupabaseClient(use_mock=True)
    
    # Testar
    beaches = client._mock_beaches()
    assert len(beaches) > 0
    assert beaches[0]["name"] == "Praia da Costa da Caparica"


def test_get_forecasts_with_mock():
    """Teste buscando previsões com mock"""
    
    client = SupabaseClient(use_mock=True)
    
    # Buscar sem beach_id
    forecasts = client._mock_forecasts()
    assert len(forecasts) == 2
    
    # Buscar com beach_id
    forecasts = client._mock_forecasts(beach_id=1)
    assert len(forecasts) == 1
    assert forecasts[0]["beach_id"] == 1


# ============================================================================
# ESTRATÉGIA 2: Fixture pytest Reutilizável
# ============================================================================

@pytest.fixture
def mock_supabase_client():
    """Fixture que fornece um cliente Supabase mockado"""
    return SupabaseClient(use_mock=True)


@pytest.fixture
def mock_supabase_with_responses():
    """Fixture com respostas mockadas mais realistas"""
    client = MagicMock()
    
    # Mock para get_beaches
    client.get_beaches.return_value = [
        {
            "id": 1,
            "name": "Praia A",
            "latitude": 38.6,
            "longitude": -9.2,
            "difficulty_level": "beginner",
        },
        {
            "id": 2,
            "name": "Praia B",
            "latitude": 38.76,
            "longitude": -9.48,
            "difficulty_level": "advanced",
        },
    ]
    
    # Mock para get_forecasts
    client.get_forecasts.return_value = [
        {
            "id": 1,
            "beach_id": 1,
            "wave_height": 1.5,
            "wave_period": 8.0,
            "condition": "good",
            "forecast_time": datetime.now(timezone.utc).isoformat(),
        }
    ]
    
    # Mock para insert_forecast
    client.insert_forecast.return_value = {
        "id": 999,
        "beach_id": 1,
        "wave_height": 2.0,
        "condition": "excellent",
    }
    
    return client


def test_with_fixture(mock_supabase_client):
    """Teste usando fixture mockada"""
    beaches = mock_supabase_client._mock_beaches()
    assert len(beaches) >= 1


def test_with_detailed_fixture(mock_supabase_with_responses):
    """Teste com fixture detalhada"""
    beaches = mock_supabase_with_responses.get_beaches()
    assert len(beaches) == 2
    assert beaches[0]["name"] == "Praia A"
    
    forecasts = mock_supabase_with_responses.get_forecasts()
    assert len(forecasts) == 1
    assert forecasts[0]["condition"] == "good"


# ============================================================================
# ESTRATÉGIA 3: Mock com Injeção de Dependência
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
# ESTRATÉGIA 4: Mocking de Erros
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
# ESTRATÉGIA 5: Usando patch para substituir imports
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
# EXEMPLO DE TESTE DE INTEGRAÇÃO SIMULADA
# ============================================================================

@pytest.fixture
def simulated_integration_client():
    """Simula um cliente com respostas mais realistas"""
    client = MagicMock()
    
    # Simular sequência realista
    client.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value = MagicMock(
        data={
            "id": "user-123",
            "email": "user@example.com",
            "created_at": "2025-10-31T12:00:00Z"
        }
    )
    
    return client


def test_simulated_integration_flow(simulated_integration_client):
    """Teste simulando fluxo de integração"""
    
    # Simular query ao banco
    result = (
        simulated_integration_client.table("users")
        .select()
        .eq("id", "user-123")
        .single()
        .execute()
    )
    
    assert result.data["email"] == "user@example.com"


# ============================================================================
# CONFTEST.PY (adicionar ao conftest.py do projeto)
# ============================================================================

"""
Adicione isto ao seu backend/tests/conftest.py:

@pytest.fixture
def mock_supabase():
    \"\"\"Mock global do Supabase para todos os testes\"\"\"
    return SupabaseClient(use_mock=True)

@pytest.fixture
def mock_env_supabase(monkeypatch):
    \"\"\"Mock de variáveis de ambiente\"\"\"
    monkeypatch.setenv("SUPABASE_URL", "https://fake.supabase.co")
    monkeypatch.setenv("SUPABASE_KEY", "fake-key")
"""
