"""
Exemplos de uso da classe ForecastService refatorada
Comparação entre implementação anterior e nova
"""

from datetime import datetime, timezone, timedelta
from app.services.forecastService import ForecastService

# ============================================================================
# EXEMPLO 1: Uso Básico (O Mais Comum)
# ============================================================================

# Criar serviço com localização e período
forecast_service = ForecastService(
    lat=40.5,      # Latitude de Aveiro, Portugal
    lon=-8.7,      # Longitude de Aveiro
    beach_facing_azimuth=180.0,  # Praia voltada para sul
)

# Gerar forecast (usa defaults: agora até agora+48h)
response = forecast_service.generate()

print(f"📍 Forecast para ({response.lat}, {response.lon})")
print(f"📊 Total de pontos: {len(response.points)}")
print(f"🌊 Período: {response.metadata['period']['start']} até {response.metadata['period']['end']}")


# ============================================================================
# EXEMPLO 2: Com Período Customizado
# ============================================================================

start = datetime(2025, 10, 28, 0, 0, tzinfo=timezone.utc)
end = datetime(2025, 10, 30, 0, 0, tzinfo=timezone.utc)

service = ForecastService(
    lat=37.0,
    lon=-25.0,  # Açores
    start=start,
    end=end,
    beach_facing_azimuth=270.0,  # Praia voltada para oeste
    timeout=30,  # Aumentar timeout para conexões lentas
)

response = service.generate(include_debug=True)


# ============================================================================
# EXEMPLO 3: Sem Azimute de Praia (Apenas Dados Brutos + Categorias)
# ============================================================================

service = ForecastService(
    lat=42.0,
    lon=-9.0,
    # beach_facing_azimuth não definido = None
)

response = service.generate()

# Neste caso, os pontos não terão informação de ângulos
for point in response.points[:3]:
    print(f"🕐 {point.time}")
    print(f"  Swell: {point.waveHeight}m ({point.swellHeightCategory})")
    print(f"  Period: {point.wavePeriod}s ({point.swellPeriodCategory})")
    print(f"  Wind: {point.windSpeed}m/s ({point.windSpeedCategory})")
    print(f"  Angles: {point.angles}")  # Será None


# ============================================================================
# EXEMPLO 4: Análise Completa de um Ponto
# ============================================================================

response = ForecastService(
    lat=40.5,
    lon=-8.7,
    beach_facing_azimuth=180.0,
).generate(include_debug=False)

if response.points:
    point = response.points[0]
    
    print(f"\n{'='*60}")
    print(f"Análise Detalhada - {point.time}")
    print(f"{'='*60}")
    
    print(f"\n🌊 SWELL (Ondulação):")
    print(f"  Altura: {point.waveHeight}m - {point.swellHeightCategory}")
    print(f"  Período: {point.wavePeriod}s - {point.swellPeriodCategory}")
    print(f"  Direção: {point.waveDirection}°")
    
    print(f"\n💨 WIND (Vento):")
    print(f"  Velocidade: {point.windSpeed}m/s - {point.windSpeedCategory}")
    print(f"  Direção: {point.windDirection}°")
    
    if point.angles:
        print(f"\n📐 RELAÇÕES À PRAIA:")
        print(f"  Swell to Beach: {point.angles['swell_to_beach']}° ({point.angles['swell_alignment']})")
        print(f"  Wind to Beach: {point.angles['wind_to_beach']}° ({point.angles['wind_alignment']})")


# ============================================================================
# EXEMPLO 5: Integração em FastAPI (Como Usado na API)
# ============================================================================

from fastapi import APIRouter, HTTPException
from app.schemas.forecastSchema import ForecastRequest, ForecastResponse

router = APIRouter(prefix="/api/forecast", tags=["forecast"])

@router.post("/point", response_model=ForecastResponse)
async def forecast_point(req: ForecastRequest):
    """Endpoint que retorna forecast completo para uma localização"""
    try:
        # Inicializar serviço com parâmetros da requisição
        service = ForecastService(
            lat=req.lat,
            lon=req.lon,
            start=req.start or datetime.now(timezone.utc),
            end=req.end or (datetime.now(timezone.utc) + timedelta(hours=48)),
            beach_facing_azimuth=req.beach_facing_azimuth,
        )
        
        # Gerar e retornar resposta
        return service.generate(include_debug=False)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# EXEMPLO 6: Comparação com Implementação Anterior
# ============================================================================

"""
ANTES (código antigo):
    service = ForecastService()  # Inicialização vazia
    raw = service.fetch_raw(40.5, -8.7, start, end)
    points = service.normalize(raw)
    for p in points:
        service.categorize_conditions(p, 180.0)
    response = ForecastResponse(
        lat=40.5,
        lon=-8.7,
        points=points,
        metadata={...}
    )

DEPOIS (novo código):
    service = ForecastService(
        lat=40.5, 
        lon=-8.7, 
        start=start, 
        end=end, 
        beach_facing_azimuth=180.0
    )
    response = service.generate()

BENEFÍCIOS:
✅ Menos linhas de código
✅ Interface mais clara (tudo encapsulado)
✅ Defaults inteligentes para start/end
✅ Métodos privados documentados implicitamente
✅ Testabilidade melhorada
✅ Menos propenso a erros
"""
