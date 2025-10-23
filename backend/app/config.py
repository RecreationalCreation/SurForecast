from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Stormglass / upstream
    stormglass_url: str = Field("https://api.stormglass.io/v2/weather/point", env="STORMGLASS_URL")
    stormglass_key: str = Field("", env="STORMGLASS_API_KEY")

    # internal caching
    raw_cache_ttl: int = Field(600, env="FORECAST_RAW_CACHE_TTL_SEC")  # seconds

    # scoring weights (defaults)
    score_weight_height: float = Field(0.4, env="SCORE_WEIGHT_HEIGHT")
    score_weight_period: float = Field(0.35, env="SCORE_WEIGHT_PERIOD")
    score_weight_wind: float = Field(0.2, env="SCORE_WEIGHT_WIND")
    score_weight_dir: float = Field(0.05, env="SCORE_WEIGHT_DIR")

    # best window defaults
    best_min_score: int = Field(60, env="BEST_MIN_SCORE")
    best_min_hours: int = Field(2, env="BEST_MIN_HOURS")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()