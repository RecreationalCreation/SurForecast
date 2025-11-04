"""
Beach API

Handles beach name resolution with intelligent caching:
1. Check database first (all variations)
2. If not found, try OSM with variations
3. Calculate orientation
4. Save to database

This is a renamed and refactored version of beachOrientationApi.
"""

import logging
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any

from app.schemas.beachSchema import BeachRequest, BeachResponse
from app.services.osm_beach_resolver import OSMBeachResolver, OSMResolutionError
from app.services.beachOrientationService import BeachOrientation
from app.services.supabase_client import SupabaseClient
from app.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/beach", tags=["beach"])


def get_supabase_client() -> SupabaseClient:
    """Dependency to get Supabase client"""
    settings = get_settings()
    return SupabaseClient(
        url=settings.supabase_url,
        key=settings.supabase_key
    )


def get_orientation_service() -> BeachOrientation:
    """Dependency to get orientation service"""
    return BeachOrientation()


def get_osm_resolver() -> OSMBeachResolver:
    """Dependency to get OSM beach resolver"""
    return OSMBeachResolver()


@router.post("/resolve", response_model=BeachResponse)
async def resolve_beach(
    request: BeachRequest,
    supabase: SupabaseClient = Depends(get_supabase_client),
    orientation_svc: BeachOrientation = Depends(get_orientation_service),
    osm_resolver: OSMBeachResolver = Depends(get_osm_resolver)
) -> Dict[str, Any]:
    """
    Resolve beach name to complete geographic data with intelligent caching.
    
    Workflow:
    1️⃣ CHECK DATABASE FIRST (try all variations)
       - For each beach_name in the list
       - Query: SELECT * FROM beaches WHERE name = ?
       - If FOUND → Return immediately (⚡ ZERO external API calls)
    
    2️⃣ DATABASE MISS: TRY OSM (with remaining variations)
       - For each beach_name not found in DB
       - Call OSMBeachResolver.resolve_beach_name_to_coords()
       - Calculate orientation for each result
       - Try to find HIGH confidence result (best for caching)
       - If no HIGH found, use first valid result as fallback
    
    3️⃣ NEW BEACH: Save to database if high confidence
       - Only beaches with HIGH confidence orientation are cached
       - Low/medium confidence beaches are returned but not saved
    
    Args:
        request: BeachRequest with list of beach name variations
    
    Returns:
        BeachResponse with complete beach information
    
    Raises:
        HTTPException 404: Beach not found in database or OSM
        HTTPException 500: Internal server error
    
    Examples:
        Request:
        {
            "beach_names": ["Praia da Luz", "Luz Beach", "Luz"]
        }
        
        Response (Database hit):
        {
            "beach_name": "Praia da Luz",
            "lat": 37.0869,
            "lon": -8.7293,
            "country": "Portugal",
            "region": "Algarve",
            "facing_azimuth": 245.0,
            "source": "database"  ← ZERO external API calls
        }
    """
    logger.info(f"[BEACH] Resolving beach with variations: {request.beach_names}")
    
    # ========================================================================
    # STEP 1: CHECK DATABASE FIRST (try all variations)
    # ========================================================================
    
    for beach_name in request.beach_names:
        logger.debug(f"[BEACH] Checking database for: {beach_name}")
        
        try:
            existing_beach = await supabase.get_beach_by_name(beach_name)
            
            if existing_beach:
                logger.info(
                    f"[BEACH] ✅ Cache hit: Found '{beach_name}' in database "
                    f"(id={existing_beach.get('id')})"
                )
                
                return {
                    "beach_name": existing_beach["name"],
                    "lat": existing_beach["latitude"],
                    "lon": existing_beach["longitude"],
                    "country": existing_beach.get("country", "Unknown"),
                    "region": existing_beach.get("region", "Unknown"),
                    "facing_azimuth": existing_beach.get("orientation"),
                    "source": "database"  # ⚡ ZERO external API calls
                }
                
        except Exception as e:
            logger.warning(f"[BEACH] Database check failed for '{beach_name}': {e}")
            continue
    
    logger.info("[BEACH] No variations found in database, trying OSM...")
    
    # ========================================================================
    # STEP 2: DATABASE MISS - TRY OSM WITH VARIATIONS
    # ========================================================================
    
    osm_data = None
    best_orientation = None
    fallback_data = None  # Store first valid result as fallback
    
    for beach_name in request.beach_names:
        logger.debug(f"[BEACH] Trying OSM for: {beach_name}")
        
        try:
            temp_osm_data = await osm_resolver.resolve_beach_name_to_coords(beach_name)
            logger.info(
                f"[BEACH] ✅ OSM resolved '{beach_name}' → "
                f"{temp_osm_data['beach_name']} ({temp_osm_data['lat']}, {temp_osm_data['lon']})"
            )
            
            # Calculate orientation for this result
            temp_orientation = orientation_svc.resolve_orientation_from_coords(
                temp_osm_data["lat"],
                temp_osm_data["lon"]
            )
            
            logger.debug(
                f"[BEACH] Orientation for '{beach_name}': "
                f"azimuth={temp_orientation.get('facing_azimuth')}, "
                f"confidence={temp_orientation['confidence']}"
            )
            
            # Store first valid result as fallback
            if fallback_data is None:
                fallback_data = (temp_osm_data, temp_orientation)
            
            # If we found HIGH confidence, use it and stop searching
            if temp_orientation["confidence"] == "high":
                logger.info(
                    f"[BEACH] ✅ Found HIGH confidence result for '{beach_name}', "
                    f"will save to database"
                )
                osm_data = temp_osm_data
                best_orientation = temp_orientation
                break  # Found high confidence! Stop searching
            else:
                logger.debug(
                    f"[BEACH] Found '{temp_orientation['confidence']}' confidence for '{beach_name}', "
                    f"continuing to search for HIGH confidence..."
                )
            
        except OSMResolutionError as e:
            logger.debug(f"[BEACH] OSM failed for '{beach_name}': {e}")
            continue
        except Exception as e:
            logger.error(f"[BEACH] Unexpected error with OSM for '{beach_name}': {e}")
            continue
    
    # If no variation worked in OSM
    if fallback_data is None:
        logger.error(
            f"[BEACH] ❌ Beach not found in database or OSM "
            f"for variations: {request.beach_names}"
        )
        raise HTTPException(
            status_code=404,
            detail=f"Beach not found in database or OSM for variations: {request.beach_names}"
        )
    
    # Use best result (high confidence) or fallback to first valid result
    if osm_data is None:
        logger.warning(
            f"[BEACH] No HIGH confidence result found in any variation, "
            f"using fallback result (will not cache)"
        )
        osm_data, best_orientation = fallback_data
    
    # ========================================================================
    # STEP 3: NEW BEACH - Save to database if high confidence
    # ========================================================================
    
    logger.info(f"[BEACH] Processing beach: {osm_data['beach_name']}")
    
    try:
        # Prepare beach data for database
        # Only save if confidence is high
        if best_orientation["confidence"] != "high":
            logger.warning(
                f"[BEACH] Skipping database save: orientation confidence is '{best_orientation['confidence']}', "
                f"only 'high' confidence beaches are saved"
            )
            # Return data without saving to database
            return {
                "beach_name": osm_data["beach_name"],
                "lat": osm_data["lat"],
                "lon": osm_data["lon"],
                "country": osm_data.get("country", "Unknown"),
                "region": osm_data.get("region", "Unknown"),
                "facing_azimuth": best_orientation.get("facing_azimuth"),
                "source": "osm"  # From OSM but not cached (low confidence)
            }
        
        beach_data = {
            "name": osm_data["beach_name"],
            "latitude": osm_data["lat"],
            "longitude": osm_data["lon"],
            "country": osm_data.get("country", "Unknown"),
            "region": osm_data.get("region", "Unknown"),
            "orientation": best_orientation.get("facing_azimuth")
        }
        
        # Save to database
        saved_beach = await supabase.insert_beach(beach_data)
        
        logger.info(
            f"[BEACH] ✅ New beach saved to database: "
            f"{osm_data['beach_name']} (id={saved_beach.get('id')})"
        )
        
        # Return complete response (high confidence beach, saved to DB)
        return {
            "beach_name": osm_data["beach_name"],
            "lat": osm_data["lat"],
            "lon": osm_data["lon"],
            "country": osm_data.get("country", "Unknown"),
            "region": osm_data.get("region", "Unknown"),
            "facing_azimuth": best_orientation.get("facing_azimuth"),
            "source": "osm"  # New beach from OSM (saved to database)
        }
        
    except Exception as e:
        logger.error(f"[BEACH] Failed to calculate orientation or save beach: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process beach data: {str(e)}"
        )


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "beach"}
