"""
Script to seed the database with example beaches and forecast data.

Usage:
    python -m scripts.seed_data
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import Base
from app.models import Beach, Forecast
from app.repositories import BeachRepository, ForecastRepository

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def seed_beaches(session: AsyncSession) -> dict[str, int]:
    """Create example beaches."""
    logger.info("Seeding beaches...")
    
    repo = BeachRepository(session)
    
    beaches_data = [
        {
            "name": "Praia da Costa",
            "country": "Portugal",
            "region": "Aveiro",
            "latitude": 40.5,
            "longitude": -8.7,
            "beach_facing_azimuth": 90.0,  # Facing East
            "description": "Popular beach in Aveiro, Portugal",
        },
        {
            "name": "Praia da Barra",
            "country": "Portugal",
            "region": "Aveiro",
            "latitude": 40.6,
            "longitude": -8.6,
            "beach_facing_azimuth": 85.0,
            "description": "Long sandy beach",
        },
        {
            "name": "Praia de Mira",
            "country": "Portugal",
            "region": "Covilhã",
            "latitude": 40.4,
            "longitude": -8.8,
            "beach_facing_azimuth": 95.0,
            "description": "Scenic beach near Mira",
        },
        {
            "name": "Sunset Beach",
            "country": "United States",
            "region": "California",
            "latitude": 34.0195,
            "longitude": -118.4912,
            "beach_facing_azimuth": 270.0,  # Facing West
            "description": "Famous beach in Malibu, California",
        },
    ]
    
    beach_ids = {}
    
    for beach_data in beaches_data:
        existing = await repo.get_by_coordinates(beach_data["latitude"], beach_data["longitude"])
        
        if existing:
            logger.info(f"Beach {beach_data['name']} already exists")
            beach_ids[beach_data["name"]] = existing.id
        else:
            beach = await repo.create(**beach_data)
            beach_ids[beach.name] = beach.id
            logger.info(f"Created beach: {beach.name} (ID: {beach.id})")
    
    await repo.commit()
    logger.info(f"Seeded {len(beach_ids)} beaches")
    return beach_ids


async def seed_forecasts(session: AsyncSession, beach_ids: dict[str, int]) -> None:
    """Create example forecasts."""
    logger.info("Seeding forecasts...")
    
    repo = ForecastRepository(session)
    
    # Create forecasts for the next 7 days
    for beach_name, beach_id in beach_ids.items():
        base_time = datetime.now(timezone.utc)
        
        for i in range(7):
            forecast_time = base_time + timedelta(days=i)
            
            # Vary conditions slightly each day
            wave_height = 1.0 + (i % 3) * 0.5
            wave_period = 10.0 + (i % 2) * 2.0
            wind_speed = 5.0 + (i % 4) * 2.0
            
            forecast = await repo.create(
                beach_id=beach_id,
                forecast_time=forecast_time,
                wave_height=wave_height,
                wave_period=wave_period,
                wave_direction=(45 + i * 30) % 360,
                wind_speed=wind_speed,
                wind_direction=(90 + i * 25) % 360,
                water_temperature=16.0 + (i % 2),
                wave_height_category="medium" if wave_height < 2.0 else "large",
                wave_period_category="medium",
                wind_speed_category="moderate" if wind_speed < 8.0 else "strong",
                wave_alignment="diagonal",
                wind_alignment="side-onshore",
                base_score=75.0 - (i % 3) * 10,
                personalization_factor=1.0,
                final_score=75.0 - (i % 3) * 10,
                scoring_explanation="Example forecast data",
            )
            
            logger.info(
                f"Created forecast for {beach_name}: "
                f"{forecast_time.strftime('%Y-%m-%d')} "
                f"(score: {forecast.final_score})"
            )
    
    await repo.commit()
    logger.info(f"Seeded forecasts for {len(beach_ids)} beaches")


async def main() -> None:
    """Main seed function."""
    settings = get_settings()
    
    # Create engine
    engine = create_async_engine(
        settings.database_url,
        echo=False,
    )
    
    # Create tables
    logger.info("Creating tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    AsyncSessionLocal = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with AsyncSessionLocal() as session:
        try:
            beach_ids = await seed_beaches(session)
            await seed_forecasts(session, beach_ids)
            logger.info("✅ Database seeding completed successfully!")
        except Exception as e:
            logger.error(f"❌ Seeding failed: {e}")
            raise
        finally:
            await session.close()
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
