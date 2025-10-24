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
    
    # Swell Height Categories (meters)
    swell_height_very_small_max: float = Field(
        0.5,
        description="Maximum threshold for 'very small' swell (meters)",
        json_schema_extra={"env": "SWELL_HEIGHT_VERY_SMALL_MAX"}
    )
    swell_height_small_max: float = Field(
        1.0,
        description="Maximum threshold for 'small' swell (meters)",
        json_schema_extra={"env": "SWELL_HEIGHT_SMALL_MAX"}
    )
    swell_height_medium_max: float = Field(
        2.0,
        description="Maximum threshold for 'medium' swell (meters)",
        json_schema_extra={"env": "SWELL_HEIGHT_MEDIUM_MAX"}
    )
    swell_height_large_max: float = Field(
        3.5,
        description="Maximum threshold for 'large' swell (meters)",
        json_schema_extra={"env": "SWELL_HEIGHT_LARGE_MAX"}
    )
    # Above this value = "very large"

    # Swell Period Categories (seconds)
    swell_period_short_max: float = Field(
        8.0,
        description="Maximum threshold for 'short' period (seconds)",
        json_schema_extra={"env": "SWELL_PERIOD_SHORT_MAX"}
    )
    swell_period_medium_max: float = Field(
        12.0,
        description="Maximum threshold for 'medium' period (seconds)",
        json_schema_extra={"env": "SWELL_PERIOD_MEDIUM_MAX"}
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
    swell_frontal_max: float = Field(
        30.0,
        description="Maximum angle for 'frontal' swell (degrees)",
        json_schema_extra={"env": "SWELL_FRONTAL_MAX"}
    )
    swell_diagonal_max: float = Field(
        60.0,
        description="Maximum angle for 'diagonal' swell (degrees)",
        json_schema_extra={"env": "SWELL_DIAGONAL_MAX"}
    )
    swell_lateral_max: float = Field(
        120.0,
        description="Maximum angle for 'lateral' swell (degrees)",
        json_schema_extra={"env": "SWELL_LATERAL_MAX"}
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
    swell_height_labels: str = Field(
        "very small,small,medium,large,very large",
        description="Swell height category labels (comma separated)",
        json_schema_extra={"env": "SWELL_HEIGHT_LABELS"}
    )
    swell_period_labels: str = Field(
        "short,medium,long",
        description="Swell period category labels (comma separated)",
        json_schema_extra={"env": "SWELL_PERIOD_LABELS"}
    )
    wind_speed_labels: str = Field(
        "weak,moderate,strong",
        description="Wind speed category labels (comma separated)",
        json_schema_extra={"env": "WIND_SPEED_LABELS"}
    )
    swell_alignment_labels: str = Field(
        "frontal,diagonal,lateral,offshore",
        description="Swell alignment labels (comma separated)",
        json_schema_extra={"env": "SWELL_ALIGNMENT_LABELS"}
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
        200,
        description="Projection distance for water detection (meters)",
        json_schema_extra={"env": "BEACH_PROJECTION_DISTANCE"}
    )
    beach_water_detection_radius: int = Field(
        50,
        description="Water detection radius around point (meters)",
        json_schema_extra={"env": "BEACH_WATER_DETECTION_RADIUS"}
    )

    # ============================================================================
    # PROPERTY HELPERS FOR PARSED LABELS
    # ============================================================================
    
    @property
    def swell_height_label_list(self) -> List[str]:
        """Returns list of swell height labels"""
        return [label.strip() for label in self.swell_height_labels.split(",")]
    
    @property
    def swell_period_label_list(self) -> List[str]:
        """Returns list of swell period labels"""
        return [label.strip() for label in self.swell_period_labels.split(",")]
    
    @property
    def wind_speed_label_list(self) -> List[str]:
        """Returns list of wind speed labels"""
        return [label.strip() for label in self.wind_speed_labels.split(",")]
    
    @property
    def swell_alignment_label_list(self) -> List[str]:
        """Returns list of swell alignment labels"""
        return [label.strip() for label in self.swell_alignment_labels.split(",")]
    
    @property
    def wind_alignment_label_list(self) -> List[str]:
        """Returns list of wind alignment labels"""
        return [label.strip() for label in self.wind_alignment_labels.split(",")]

    # ============================================================================
    # VALIDATORS
    # ============================================================================

    @field_validator("swell_height_very_small_max", "swell_height_small_max", 
                    "swell_height_medium_max", "swell_height_large_max")
    @classmethod
    def validate_swell_heights(cls, v):
        if v <= 0:
            raise ValueError("Height thresholds must be positive")
        return v

    @field_validator("swell_period_short_max", "swell_period_medium_max")
    @classmethod
    def validate_swell_periods(cls, v):
        if v <= 0:
            raise ValueError("Period thresholds must be positive")
        return v

    @field_validator("wind_speed_weak_max", "wind_speed_moderate_max")
    @classmethod
    def validate_wind_speeds(cls, v):
        if v <= 0:
            raise ValueError("Wind speed thresholds must be positive")
        return v

    @field_validator("swell_frontal_max", "swell_diagonal_max", "swell_lateral_max",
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