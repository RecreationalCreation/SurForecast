"""
PersonalizationService: Calculate personalized forecast scores based on user profile.

Implements deterministic scoring logic combining:
- Base physical forecast data
- User preferences (SurfStyle, SkillLevel, WavePreference, WindTolerance, etc)
- Environmental factors (time of day, crowd level)
- Caching in UserForecastScore for performance
"""

from typing import Optional, Dict
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import and_, select

from app.models import Forecast, UserProfile, UserForecastScore, User
from app.models.user_profile import SurfStyle, SkillLevel, PreferredWave, WindTolerance, TimeOfDay, CrowdTolerance


class PersonalizationService:
    """
    Calculates personalized forecast scores combining physical data and user preferences.
    
    Score Formula:
        PersonalizedScore = BaseScore * PersonalizationFactor
        PersonalizationFactor = sum of weighted component factors
        
    Components (weighted):
        - Wave height match (30%)
        - Wave period quality (20%)
        - Wind assessment (20%)
        - Skill alignment (15%)
        - Time preference (10%)
        - Crowd tolerance (5%)
    
    Range: 0-100 (higher = better for user)
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def calculate_and_cache_score(
        self,
        user_id: int,
        forecast_id: int,
        recalculate: bool = False
    ) -> Optional[UserForecastScore]:
        """
        Calculate or retrieve cached personalized score.
        
        Args:
            user_id: User ID
            forecast_id: Forecast ID
            recalculate: Force recalculation (ignore cache)
            
        Returns:
            UserForecastScore with calculated values, or None if user/forecast not found
        """
        
        # Try cache first (unless forced recalculate)
        if not recalculate:
            cached = await self._get_cached_score(user_id, forecast_id)
            if cached:
                return cached
        
        # Fetch user profile with eager loading (selectinload for async)
        user_query = select(User).where(User.id == user_id).options(selectinload(User.profile))
        user_result = await self.session.execute(user_query)
        user = user_result.scalar_one_or_none()
        
        forecast = await self.session.get(Forecast, forecast_id)
        
        if not user or not forecast or not user.profile:
            return None
        
        # Calculate score
        base_score = self._calculate_base_score(forecast)
        components = self._calculate_personalization_factors(user.profile, forecast)
        personalization_factor = sum(components.values())
        personalized_score = base_score * personalization_factor
        
        # Clamp to 0-100
        personalized_score = max(0, min(100, personalized_score))
        
        # Upsert into database
        user_score = await self._upsert_score(
            user_id=user_id,
            forecast_id=forecast_id,
            personalized_score=personalized_score,
            personalization_factor=personalization_factor,
            score_breakdown=components
        )
        
        return user_score
    
    async def _get_cached_score(self, user_id: int, forecast_id: int) -> Optional[UserForecastScore]:
        """Retrieve cached score if exists."""
        query = select(UserForecastScore).where(
            and_(
                UserForecastScore.user_id == user_id,
                UserForecastScore.forecast_id == forecast_id
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def _upsert_score(
        self,
        user_id: int,
        forecast_id: int,
        personalized_score: float,
        personalization_factor: float,
        score_breakdown: Dict[str, float]
    ) -> UserForecastScore:
        """Create or update score in database."""
        from sqlalchemy import select
        
        # Try to get existing
        query = select(UserForecastScore).where(
            and_(
                UserForecastScore.user_id == user_id,
                UserForecastScore.forecast_id == forecast_id
            )
        )
        result = await self.session.execute(query)
        score = result.scalar_one_or_none()
        
        if score:
            # Update existing
            score.personalized_score = personalized_score
            score.personalization_factor = personalization_factor
            score.score_breakdown = score_breakdown
            score.calculated_at = datetime.now(timezone.utc)
        else:
            # Create new
            score = UserForecastScore(
                user_id=user_id,
                forecast_id=forecast_id,
                personalized_score=personalized_score,
                personalization_factor=personalization_factor,
                score_breakdown=score_breakdown,
            )
            self.session.add(score)
        
        await self.session.flush()
        return score
    
    def _calculate_base_score(self, forecast: Forecast) -> float:
        """
        Calculate base physical score from forecast data.
        
        Factors:
        - Swell height (optimal range from 1-3m)
        - Wave period (15-20s is ideal)
        - Wind (offshore/light preferred)
        - Temperature (comfortable range)
        
        Returns: 0-100 score based on physical conditions
        """
        
        score = 50.0  # Start at neutral
        
        # Wave height scoring (35% influence)
        if forecast.swell_height:
            wave_height = forecast.swell_height
            if 1.0 <= wave_height <= 3.0:
                # Peak performance range
                score += 35 * (1 - abs(wave_height - 2.0) / 2.0)
            elif wave_height > 3.0:
                # Too big but potentially good for experts
                score += 10
            elif wave_height < 1.0:
                # Too small
                score += 5
        
        # Wave period scoring (25% influence)
        if forecast.swell_period:
            period = forecast.swell_period
            if 12 <= period <= 18:
                # Good period
                score += 25 * (1 - abs(period - 15) / 10.0)
            elif period > 18:
                # Long period, very good
                score += 20
            elif period < 12:
                # Short period, choppy
                score += 5
        
        # Wind scoring (20% influence)
        if forecast.wind_speed is not None:
            wind = forecast.wind_speed
            if wind <= 10:
                # Light/offshore
                score += 20
            elif wind <= 20:
                # Moderate
                score += 10
            # Strong wind penalizes naturally by lower score
        
        # Temperature scoring (10% influence)
        if forecast.air_temperature is not None:
            temp = forecast.air_temperature
            if 15 <= temp <= 25:
                # Comfortable range
                score += 10
            elif 10 <= temp < 15 or 25 < temp <= 30:
                # Acceptable
                score += 5
        
        return min(100, max(0, score))
    
    def _calculate_personalization_factors(
        self,
        profile: UserProfile,
        forecast: Forecast
    ) -> Dict[str, float]:
        """
        Calculate personalization factor components based on user profile.
        
        Returns dict of component factors (0-1 each), sum represents total multiplier
        """
        
        components = {}
        
        # 1. Wave height preference (30% weight)
        components["wave_height_match"] = self._evaluate_wave_height(
            forecast.swell_height,
            profile.preferred_wave,
            profile.min_wave_height,
            profile.max_wave_height
        ) * 0.30
        
        # 2. Wave period quality (20% weight)
        components["wave_period_quality"] = self._evaluate_wave_period(
            forecast.swell_period,
            profile.skill_level
        ) * 0.20
        
        # 3. Wind assessment (20% weight)
        components["wind_assessment"] = self._evaluate_wind(
            forecast.wind_speed,
            forecast.swell_direction,
            profile.wind_tolerance
        ) * 0.20
        
        # 4. Skill alignment (15% weight)
        components["skill_alignment"] = self._evaluate_skill_alignment(
            forecast.swell_height,
            profile.skill_level
        ) * 0.15
        
        # 5. Time preference (10% weight)
        if profile.preferred_time_of_day:
            components["time_preference"] = self._evaluate_time_preference(
                profile.preferred_time_of_day
            ) * 0.10
        else:
            components["time_preference"] = 0.8 * 0.10  # Neutral default
        
        # 6. Crowd tolerance (5% weight)
        components["crowd_tolerance"] = self._evaluate_crowd_tolerance(
            forecast.crowd_level,
            profile.crowd_tolerance
        ) * 0.05
        
        return components
    
    def _evaluate_wave_height(
        self,
        wave_height: Optional[float],
        preferred_wave: Optional[str],
        min_height: Optional[float],
        max_height: Optional[float]
    ) -> float:
        """Evaluate wave height match (0-1)."""
        
        if not wave_height:
            return 0.5  # Neutral
        
        # User-defined range takes precedence
        if min_height is not None and max_height is not None:
            if min_height <= wave_height <= max_height:
                # Perfect match
                optimal = (min_height + max_height) / 2
                deviation = abs(wave_height - optimal) / max(0.5, (max_height - min_height) / 2)
                return max(0, 1 - deviation)
            else:
                return 0.2  # Out of range
        
        # Fall back to preferred_wave enum
        if preferred_wave == PreferredWave.SMALL:
            if wave_height < 1.0:
                return 1.0
            elif wave_height < 2.0:
                return 0.6
            return 0.2
        elif preferred_wave == PreferredWave.MEDIUM:
            if 1.0 <= wave_height <= 2.0:
                return 1.0
            elif 0.5 <= wave_height <= 3.0:
                return 0.7
            return 0.3
        elif preferred_wave == PreferredWave.LARGE:
            if wave_height > 2.0:
                return 1.0
            elif wave_height > 1.0:
                return 0.6
            return 0.2
        
        return 0.7  # Default acceptable
    
    def _evaluate_wave_period(
        self,
        period: Optional[float],
        skill_level: Optional[str]
    ) -> float:
        """Evaluate wave period quality (0-1)."""
        
        if not period:
            return 0.5
        
        # Better period = higher multiplier
        if 15 <= period <= 20:
            return 1.0  # Excellent
        elif 12 <= period < 15 or 20 < period <= 25:
            return 0.85  # Very good
        elif 10 <= period < 12 or 25 < period <= 30:
            return 0.6  # Acceptable
        else:
            return 0.3  # Poor
    
    def _evaluate_wind(
        self,
        wind_speed: Optional[float],
        wind_direction: Optional[str],
        wind_tolerance: Optional[str]
    ) -> float:
        """Evaluate wind conditions (0-1)."""
        
        if not wind_speed:
            return 0.5
        
        # Base penalty for strong wind
        if wind_tolerance == WindTolerance.OFFSHORE_ONLY:
            if wind_speed <= 10:
                return 1.0
            elif wind_speed <= 15:
                return 0.5
            return 0.1
        elif wind_tolerance == WindTolerance.MODERATE:
            if wind_speed <= 15:
                return 1.0
            elif wind_speed <= 25:
                return 0.7
            return 0.2
        else:  # WindTolerance.ANY
            if wind_speed <= 25:
                return 1.0
            elif wind_speed <= 35:
                return 0.6
            return 0.2
        
        return 0.7
    
    def _evaluate_skill_alignment(
        self,
        wave_height: Optional[float],
        skill_level: Optional[str]
    ) -> float:
        """Evaluate if wave height matches user skill level (0-1)."""
        
        if not wave_height:
            return 0.5
        
        if skill_level == SkillLevel.BEGINNER:
            if wave_height < 1.0:
                return 1.0
            elif wave_height < 1.5:
                return 0.7
            return 0.2
        elif skill_level == SkillLevel.INTERMEDIATE:
            if 1.0 <= wave_height <= 2.0:
                return 1.0
            elif 0.5 <= wave_height <= 3.0:
                return 0.7
            return 0.2
        elif skill_level == SkillLevel.ADVANCED:
            if 1.5 <= wave_height <= 3.0:
                return 1.0
            elif 0.8 <= wave_height <= 4.0:
                return 0.8
            return 0.3
        elif skill_level == SkillLevel.EXPERT:
            if wave_height >= 2.0:
                return 1.0
            elif wave_height >= 1.0:
                return 0.7
            return 0.2
        
        return 0.7
    
    def _evaluate_time_preference(self, time_of_day: Optional[str]) -> float:
        """Evaluate time of day preference (0-1)."""
        
        # This would integrate with actual forecast time
        # For now, return neutral - in future, compare with actual forecast time
        if time_of_day == TimeOfDay.ANY:
            return 1.0
        
        # Default neutral
        return 0.8
    
    def _evaluate_crowd_tolerance(
        self,
        crowd_level: Optional[str],
        crowd_tolerance: Optional[str]
    ) -> float:
        """Evaluate crowd level tolerance (0-1)."""
        
        if not crowd_level:
            return 0.7  # Neutral
        
        if crowd_tolerance == CrowdTolerance.LOW:
            if crowd_level == "low":
                return 1.0
            elif crowd_level == "moderate":
                return 0.4
            return 0.1
        elif crowd_tolerance == CrowdTolerance.MODERATE:
            if crowd_level in ["low", "moderate"]:
                return 1.0
            return 0.4
        else:  # CrowdTolerance.HIGH
            return 1.0  # Accepts any crowd level
        
        return 0.7
