from __future__ import annotations
from typing import Optional, Dict, Any, Literal

from pydantic import BaseModel, Field


class OrientationRequest(BaseModel):
    """
    Input payload for resolving beach orientation.

    lat/lon: point to resolve against the coastline.
    """
    lat: float = Field(..., description="Latitude in decimal degrees")
    lon: float = Field(..., description="Longitude in decimal degrees")


class OrientationDebug(BaseModel):
    used_radius_m: Optional[int] = Field(None, description="Radius (meters) used to find coastline")
    tangent_bearing: Optional[float] = Field(None, description="Computed tangent bearing (degrees)")
    water_sides: Optional[list] = Field(None, description="Boolean list indicating water presence on both normal sides")
    samples: Optional[list] = Field(None, description="Sampled points used for water checks (lat, lon tuples)")


class OrientationResponse(BaseModel):
    """
    Response returned by the orientation service.
    """
    lat: float = Field(..., description="Queried latitude")
    lon: float = Field(..., description="Queried longitude")
    facing_azimuth: Optional[float] = Field(
        None,
        description="Ocean-facing azimuth in degrees (0-360). None when not computable."
    )
    confidence: Literal["low", "medium", "high"] = Field(
        ...,
        description="Heuristic confidence level for the computed facing_azimuth"
    )
    beach_name: Optional[str] = Field(
        None,
        description="Name of the beach found at the coordinates (if any)"
    )
    country: Optional[str] = Field(
        None,
        description="Country where the beach is located"
    )
    region: Optional[str] = Field(
        None,
        description="Region/state where the beach is located"
    )
    note: Optional[str] = Field(None, description="Optional human-readable note (e.g. why computation failed)")
    debug: Optional[Dict[str, Any]] = Field(None, description="Optional debug information (only for internal use)")