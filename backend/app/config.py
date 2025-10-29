from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict, field_validator
from typing import List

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

    # ============================================================================
    # FORECAST CATEGORIZATION SETTINGS
    # ============================================================================
    
    # Wave Height Categories (meters)
    wave_height_very_small_max: float = Field(
        0.5,
        description="Maximum threshold for 'very small' wave (meters)",
        json_schema_extra={"env": "WAVE_HEIGHT_VERY_SMALL_MAX"}
    )
    wave_height_small_max: float = Field(
        1.0,
        description="Maximum threshold for 'small' wave (meters)",
        json_schema_extra={"env": "WAVE_HEIGHT_SMALL_MAX"}
    )
    wave_height_medium_max: float = Field(
        2.0,
        description="Maximum threshold for 'medium' wave (meters)",
        json_schema_extra={"env": "WAVE_HEIGHT_MEDIUM_MAX"}
    )
    wave_height_large_max: float = Field(
        3.5,
        description="Maximum threshold for 'large' wave (meters)",
        json_schema_extra={"env": "WAVE_HEIGHT_LARGE_MAX"}
    )
    # Above this value = "very large"

    # Wave Period Categories (seconds)
    wave_period_short_max: float = Field(
        8.0,
        description="Maximum threshold for 'short' period (seconds)",
        json_schema_extra={"env": "WAVE_PERIOD_SHORT_MAX"}
    )
    wave_period_medium_max: float = Field(
        12.0,
        description="Maximum threshold for 'medium' period (seconds)",
        json_schema_extra={"env": "WAVE_PERIOD_MEDIUM_MAX"}
    )
    # Above this value = "long"

    # Wind Speed Categories (m/s)
    wind_speed_weak_max: float = Field(
        3.0,
        description="Maximum threshold for 'weak' wind (m/s)",
        json_schema_extra={"env": "WIND_SPEED_WEAK_MAX"}
    )
    wind_speed_moderate_max: float = Field(
        8.0,
        description="Maximum threshold for 'moderate' wind (m/s)",
        json_schema_extra={"env": "WIND_SPEED_MODERATE_MAX"}
    )
    # Above this value = "strong"

    # Angular Classification Thresholds (degrees)
    wave_frontal_max: float = Field(
        30.0,
        description="Maximum angle for 'frontal' wave (degrees)",
        json_schema_extra={"env": "WAVE_FRONTAL_MAX"}
    )
    wave_diagonal_max: float = Field(
        60.0,
        description="Maximum angle for 'diagonal' wave (degrees)",
        json_schema_extra={"env": "WAVE_DIAGONAL_MAX"}
    )
    wave_lateral_max: float = Field(
        120.0,
        description="Maximum angle for 'lateral' wave (degrees)",
        json_schema_extra={"env": "WAVE_LATERAL_MAX"}
    )
    # Above this value = "offshore"

    wind_onshore_max: float = Field(
        45.0,
        description="Maximum angle for 'onshore' wind (degrees)",
        json_schema_extra={"env": "WIND_ONSHORE_MAX"}
    )
    wind_side_onshore_max: float = Field(
        90.0,
        description="Maximum angle for 'side-onshore' wind (degrees)",
        json_schema_extra={"env": "WIND_SIDE_ONSHORE_MAX"}
    )
    wind_side_offshore_max: float = Field(
        135.0,
        description="Maximum angle for 'side-offshore' wind (degrees)",
        json_schema_extra={"env": "WIND_SIDE_OFFSHORE_MAX"}
    )
    # Above this value = "offshore"

    # Category Labels (customizable for i18n)
    wave_height_labels: str = Field(
        "very small,small,medium,large,very large",
        description="Wave height category labels (comma separated)",
        json_schema_extra={"env": "WAVE_HEIGHT_LABELS"}
    )
    wave_period_labels: str = Field(
        "short,medium,long",
        description="Wave period category labels (comma separated)",
        json_schema_extra={"env": "WAVE_PERIOD_LABELS"}
    )
    wind_speed_labels: str = Field(
        "weak,moderate,strong",
        description="Wind speed category labels (comma separated)",
        json_schema_extra={"env": "WIND_SPEED_LABELS"}
    )
    wave_alignment_labels: str = Field(
        "frontal,diagonal,lateral,offshore",
        description="Wave alignment labels (comma separated)",
        json_schema_extra={"env": "WAVE_ALIGNMENT_LABELS"}
    )
    wind_alignment_labels: str = Field(
        "onshore,side-onshore,side-offshore,offshore",
        description="Wind alignment labels (comma separated)",
        json_schema_extra={"env": "WIND_ALIGNMENT_LABELS"}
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
    # PROPERTY HELPERS FOR PARSED LABELS
    # ============================================================================
    
    @property
    def wave_height_label_list(self) -> List[str]:
        """Returns list of wave height labels"""
        return [label.strip() for label in self.wave_height_labels.split(",")]
    
    @property
    def wave_period_label_list(self) -> List[str]:
        """Returns list of wave period labels"""
        return [label.strip() for label in self.wave_period_labels.split(",")]
    
    @property
    def wind_speed_label_list(self) -> List[str]:
        """Returns list of wind speed labels"""
        return [label.strip() for label in self.wind_speed_labels.split(",")]
    
    @property
    def wave_alignment_label_list(self) -> List[str]:
        """Returns list of wave alignment labels"""
        return [label.strip() for label in self.wave_alignment_labels.split(",")]
    
    @property
    def wind_alignment_label_list(self) -> List[str]:
        """Returns list of wind alignment labels"""
        return [label.strip() for label in self.wind_alignment_labels.split(",")]

    # ============================================================================
    # VALIDATORS
    # ============================================================================

    @field_validator("wave_height_very_small_max", "wave_height_small_max", 
                    "wave_height_medium_max", "wave_height_large_max")
    @classmethod
    def validate_wave_heights(cls, v):
        if v <= 0:
            raise ValueError("Height thresholds must be positive")
        return v

    @field_validator("wave_period_short_max", "wave_period_medium_max")
    @classmethod
    def validate_wave_periods(cls, v):
        if v <= 0:
            raise ValueError("Period thresholds must be positive")
        return v

    @field_validator("wind_speed_weak_max", "wind_speed_moderate_max")
    @classmethod
    def validate_wind_speeds(cls, v):
        if v <= 0:
            raise ValueError("Wind speed thresholds must be positive")
        return v

    @field_validator("wave_frontal_max", "wave_diagonal_max", "wave_lateral_max",
                    "wind_onshore_max", "wind_side_onshore_max", "wind_side_offshore_max")
    @classmethod
    def validate_angles(cls, v):
        if not 0 <= v <= 180:
            raise ValueError("Angle thresholds must be between 0 and 180 degrees")
        return v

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