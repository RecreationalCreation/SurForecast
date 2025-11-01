from typing import Optional
from fastapi import APIRouter, HTTPException

from app.services.beachOrientationService import BeachOrientation
from app.services.supabase_client import SupabaseClient
from app.schemas.beachOrientationSchema import OrientationRequest, OrientationResponse
from app.config import get_settings

router = APIRouter(prefix="/api/beach", tags=["beach"])


@router.post("/resolve", response_model=OrientationResponse)
async def resolve_beach(req: OrientationRequest):
    """
    Resolve beach orientation (coastline tangent + ocean-facing azimuth).
    Also retrieves the beach name and saves the result to the 'beach' table in Supabase.
    
    Se já existe um registro com as mesmas coordenadas, retorna os dados da BD 
    sem chamar o método resolve() novamente.
    """
    try:
        settings = get_settings()
        supabase = SupabaseClient(settings.supabase_url, settings.supabase_key)
        
        # 1. Resolver para obter o nome da praia
        svc = BeachOrientation()
        result = svc.resolve(req.lat, req.lon)
        beach_name = result.get("beach_name")
        
        # 2. Verificar se já existe registro com esse nome
        existing_beach = None
        if beach_name:
            existing_beach = await supabase.get_beach_by_name(beach_name)
        
        if existing_beach:
            # Retornar dados da BD
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"✅ Praia encontrada na BD: {existing_beach.get('name')}")
            
            return OrientationResponse(
                lat=existing_beach.get("lat") or existing_beach.get("latitude"),
                lon=existing_beach.get("lon") or existing_beach.get("longitude"),
                facing_azimuth=existing_beach.get("azimuth"),
                confidence=existing_beach.get("confidence", "low"),
                beach_name=existing_beach.get("name"),
                note="Dados recuperados da base de dados",
                debug=None,
            )
        
        # 3. Se não existe, preparar dados para salvar na tabela 'beaches'
        beach_data = {
            "name": result.get("beach_name"),
            "latitude": result.get("lat"),
            "longitude": result.get("lon"),
            "orientation": result.get("facing_azimuth")
        }
        
        # Salvar na tabela 'beaches' do Supabase usando insert_beach
        try:
            await supabase.insert_beach(beach_data)
        except Exception as db_error:
            # Log do erro mas não falha a requisição
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"⚠️  Falha ao salvar na tabela 'beaches': {db_error}")
        
        # Retornar resposta do resolve
        return OrientationResponse(
            lat=result.get("lat"),
            lon=result.get("lon"),
            facing_azimuth=result.get("facing_azimuth"),
            confidence=result.get("confidence", "low"),
            beach_name=result.get("beach_name"),
            note=result.get("note"),
            debug=result.get("debug"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))