"""
Beach API Schemas

Defines request and response models for the beach resolution API.
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class BeachRequest(BaseModel):
    """
    Request model for beach resolution.
    
    Accepts a list of beach name variations to maximize the chance
    of finding the beach in database or OSM.
    
    Examples:
        {"beach_names": ["Praia da Luz", "Luz Beach", "Luz"]}
        {"beach_names": ["Bondi Beach", "Bondi"]}
    """
    beach_names: List[str] = Field(
        ...,
        description="List of beach name variations to try",
        min_items=1,
        example=["Praia da Luz", "Luz Beach", "Luz"]
    )


class BeachResponse(BaseModel):
    """
    Response model for beach resolution.
    
    Contains complete beach information including:
    - OSM normalized name
    - Geographic coordinates
    - Country and region
    - Beach orientation (facing direction)
    - Data source (database or osm)
    
    Note: Only beaches with HIGH confidence orientation are saved to database.
    Low/medium confidence beaches are returned but not cached.
    """
    beach_name: str = Field(..., description="OSM canonical beach name")
    lat: float = Field(..., description="Latitude")
    lon: float = Field(..., description="Longitude")
    country: str = Field(..., description="Country")
    region: str = Field(..., description="Region/State")
    facing_azimuth: Optional[float] = Field(None, description="Beach facing direction in degrees (0-360)")
    source: str = Field(..., description="Data source: 'database' or 'osm'")
    
    class Config:
        schema_extra = {
            "example": {
                "beach_name": "Praia da Luz",
                "lat": 37.0869,
                "lon": -8.7293,
                "country": "Portugal",
                "region": "Algarve",
                "facing_azimuth": 245.0,
                "source": "database"
            }
        }
