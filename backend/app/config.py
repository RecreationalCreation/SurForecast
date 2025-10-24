from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict, field_validator

class Settings(BaseSettings):
    """Configurações da aplicação SurForecast"""
    
    model_config = ConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Stormglass / upstream
    stormglass_url: str = Field(
        "https://api.stormglass.io/v2/weather/point",
        description="URL base da API Stormglass",
        json_schema_extra={"env": "STORMGLASS_URL"}
    )
    stormglass_key: str | None = Field(None, validation_alias="STORMGLASS_API_KEY")
    stormglass_timeout: int = Field(
        10,
        description="Timeout para requisições Stormglass (segundos)",
        json_schema_extra={"env": "STORMGLASS_TIMEOUT_SEC"}
    )

    # internal caching
    raw_cache_ttl: int = Field(
        600,
        description="TTL do cache de dados brutos (segundos)",
        json_schema_extra={"env": "FORECAST_RAW_CACHE_TTL_SEC"}
    )

    # scoring weights (defaults)
    score_weight_height: float = Field(
        0.4,
        description="Peso para altura das ondas (0-1)",
        json_schema_extra={"env": "SCORE_WEIGHT_HEIGHT"}
    )
    score_weight_period: float = Field(
        0.35,
        description="Peso para período das ondas (0-1)",
        json_schema_extra={"env": "SCORE_WEIGHT_PERIOD"}
    )
    score_weight_wind: float = Field(
        0.2,
        description="Peso para vento (0-1)",
        json_schema_extra={"env": "SCORE_WEIGHT_WIND"}
    )
    score_weight_dir: float = Field(
        0.05,
        description="Peso para direção das ondas (0-1)",
        json_schema_extra={"env": "SCORE_WEIGHT_DIR"}
    )

    # best window defaults
    best_min_score: int = Field(
        10,
        description="Score mínimo para considerar uma janela (0-100)",
        json_schema_extra={"env": "BEST_MIN_SCORE"}
    )
    best_min_hours: int = Field(
        2,
        description="Duração mínima da melhor janela (horas)",
        json_schema_extra={"env": "BEST_MIN_HOURS"}
    )

    # logging
    log_level: str = Field(
        "INFO",
        description="Nível de logging (DEBUG, INFO, WARNING, ERROR)",
        json_schema_extra={"env": "LOG_LEVEL"}
    )

    # beach orientation service
    overpass_url: str = Field(
        "https://overpass-api.de/api/interpreter",
        description="URL da API Overpass para consulta de coastline",
        json_schema_extra={"env": "OVERPASS_URL"}
    )
    overpass_timeout: int = Field(
        25,
        description="Timeout para requisições Overpass (segundos)",
        json_schema_extra={"env": "OVERPASS_TIMEOUT_SEC"}
    )
    overpass_coastline_timeout: int = Field(
        30,
        description="Timeout para query de coastline (segundos)",
        json_schema_extra={"env": "OVERPASS_COASTLINE_TIMEOUT_SEC"}
    )
    overpass_water_timeout: int = Field(
        15,
        description="Timeout para query de detecção de água (segundos)",
        json_schema_extra={"env": "OVERPASS_WATER_TIMEOUT_SEC"}
    )
    beach_search_radii: str = Field(
        "100,300,1000,3000",
        description="Raios de busca de coastline em metros (separados por vírgula)",
        json_schema_extra={"env": "BEACH_SEARCH_RADII"}
    )
    beach_projection_distance: int = Field(
        200,
        description="Distância de projeção para detecção de água (metros)",
        json_schema_extra={"env": "BEACH_PROJECTION_DISTANCE"}
    )
    beach_water_detection_radius: int = Field(
        50,
        description="Raio de detecção de água ao redor de ponto (metros)",
        json_schema_extra={"env": "BEACH_WATER_DETECTION_RADIUS"}
    )

    @field_validator("score_weight_height", "score_weight_period", "score_weight_wind", "score_weight_dir")
    @classmethod
    def validate_weights(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("Peso deve estar entre 0 e 1")
        return v

    @field_validator("best_min_score")
    @classmethod
    def validate_score(cls, v):
        if not 0 <= v <= 100:
            raise ValueError("Score deve estar entre 0 e 100")
        return v

    @field_validator("best_min_hours")
    @classmethod
    def validate_hours(cls, v):
        if v < 1:
            raise ValueError("Horas mínimas deve ser >= 1")
        return v

    @field_validator("beach_search_radii")
    @classmethod
    def validate_search_radii(cls, v):
        try:
            radii = [int(r.strip()) for r in v.split(",")]
            if not all(r > 0 for r in radii):
                raise ValueError("Todos os raios devem ser positivos")
            return v
        except ValueError as e:
            raise ValueError(f"beach_search_radii inválido: {e}")

    @field_validator("beach_projection_distance", "beach_water_detection_radius")
    @classmethod
    def validate_distances(cls, v):
        if v <= 0:
            raise ValueError("Distância deve ser positiva")
        return v

@lru_cache()
def get_settings() -> Settings:
    """Retorna instância cacheada das configurações"""
    return Settings()