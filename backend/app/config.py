from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict, field_validator

class Settings(BaseSettings):
    """SurfForecast application settings"""
    
    model_config = ConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # ============================================================================
    # DATABASE SETTINGS
    # ============================================================================
    database_url: str = Field(
        "postgresql+asyncpg://surforecast:surforecast_dev@localhost:5432/surforecast_db",
        description="Async PostgreSQL connection string (postgresql+asyncpg://user:pass@host:port/db)",
        json_schema_extra={"env": "DATABASE_URL"}
    )
    db_echo: bool = Field(
        False,
        description="Echo SQL queries to log (DEBUG mode)",
        json_schema_extra={"env": "DB_ECHO"}
    )
    db_pool_size: int = Field(
        5,
        description="SQLAlchemy connection pool size",
        json_schema_extra={"env": "DB_POOL_SIZE"}
    )
    db_max_overflow: int = Field(
        10,
        description="SQLAlchemy pool overflow size (extra connections)",
        json_schema_extra={"env": "DB_MAX_OVERFLOW"}
    )
    db_pool_recycle: int = Field(
        3600,
        description="Recycle connections after N seconds (handles DB timeout)",
        json_schema_extra={"env": "DB_POOL_RECYCLE"}
    )

    # Stormglass / upstream
    stormglass_url: str = Field(
        "https://api.stormglass.io/v2/weather/point",
        description="Base URL for Stormglass API",
        json_schema_extra={"env": "STORMGLASS_URL"}
    )
    stormglass_key: str | None = Field(None, validation_alias="STORMGLASS_API_KEY")
    stormglass_timeout: int = Field(
        10,
        description="Timeout for Stormglass requests (seconds)",
        json_schema_extra={"env": "STORMGLASS_TIMEOUT_SEC"}
    )

    # internal caching
    raw_cache_ttl: int = Field(
        600,
        description="TTL for raw data cache (seconds)",
        json_schema_extra={"env": "FORECAST_RAW_CACHE_TTL_SEC"}
    )

    # logging
    log_level: str = Field(
        "INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)",
        json_schema_extra={"env": "LOG_LEVEL"}
    )

    # beach orientation service
    overpass_url: str = Field(
        "https://overpass-api.de/api/interpreter",
        description="Overpass API URL for coastline queries",
        json_schema_extra={"env": "OVERPASS_URL"}
    )
    overpass_timeout: int = Field(
        25,
        description="Timeout for Overpass requests (seconds)",
        json_schema_extra={"env": "OVERPASS_TIMEOUT_SEC"}
    )
    overpass_coastline_timeout: int = Field(
        30,
        description="Timeout for coastline queries (seconds)",
        json_schema_extra={"env": "OVERPASS_COASTLINE_TIMEOUT_SEC"}
    )
    overpass_water_timeout: int = Field(
        15,
        description="Timeout for water detection queries (seconds)",
        json_schema_extra={"env": "OVERPASS_WATER_TIMEOUT_SEC"}
    )
    beach_search_radii: str = Field(
        "100,300,1000,3000",
        description="Coastline search radii in meters (comma separated)",
        json_schema_extra={"env": "BEACH_SEARCH_RADII"}
    )
    beach_projection_distance: int = Field(
        50,
        description="Projection distance for water detection (meters)",
        json_schema_extra={"env": "BEACH_PROJECTION_DISTANCE"}
    )
    beach_water_detection_radius: int = Field(
        30,
        description="Water detection radius around point (meters)",
        json_schema_extra={"env": "BEACH_WATER_DETECTION_RADIUS"}
    )

    # ============================================================================
    # VALIDATORS
    # ============================================================================

    @field_validator("beach_search_radii")
    @classmethod
    def validate_search_radii(cls, v):
        try:
            radii = [int(r.strip()) for r in v.split(",")]
            if not all(r > 0 for r in radii):
                raise ValueError("All radii must be positive")
            return v
        except ValueError as e:
            raise ValueError(f"Invalid beach_search_radii: {e}")

    @field_validator("beach_projection_distance", "beach_water_detection_radius")
    @classmethod
    def validate_distances(cls, v):
        if v <= 0:
            raise ValueError("Distance must be positive")
        return v

@lru_cache()
def get_settings() -> Settings:
    """Returns cached settings instance"""
    return Settings()