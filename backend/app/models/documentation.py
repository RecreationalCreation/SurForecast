"""
Models Documentation Layer

IMPORTANTE: Este módulo NÃO usa SQLAlchemy ORM.
Estas são apenas definições Pydantic para:
  1. IDE autocomplete e type hints
  2. Documentação do schema do banco
  3. Validação de requests/responses
  
O banco real está no Supabase PostgreSQL.
Use app.services.supabase_client para acessar dados.

Referência de tabelas:
  - users: Usuários da aplicação
  - user_profiles: Perfis de usuários
  - user_preferences: Preferências personalizadas
  - beaches: Praias cadastradas
  - forecasts: Previsões de ondas
  - saved_forecasts: Previsões salvas por usuários
  - chat_messages: Histórico de mensagens do chat
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from uuid import UUID


# ============================================================================
# USER MODELS
# ============================================================================

class UserBase(BaseModel):
    """Base model para usuário"""
    email: str
    username: Optional[str] = None
    full_name: Optional[str] = None
    role: str = "user"
    is_active: bool = True


class User(UserBase):
    """Modelo completo de usuário (com ID)"""
    id: UUID
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class UserCreate(UserBase):
    """Schema para criar novo usuário"""
    pass


class UserUpdate(BaseModel):
    """Schema para atualizar usuário"""
    email: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None


# ============================================================================
# USER PROFILE MODELS
# ============================================================================

class UserProfileBase(BaseModel):
    """Base model para perfil de usuário"""
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    skill_level: Optional[str] = Field(
        None, description="beginner | intermediate | advanced"
    )
    preferred_wind_direction: Optional[str] = None
    preferred_wave_height_min: float = 0.5
    preferred_wave_height_max: float = 2.5
    preferred_time_window: Optional[str] = None


class UserProfile(UserProfileBase):
    """Modelo completo de perfil"""
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class UserProfileCreate(UserProfileBase):
    """Schema para criar perfil"""
    user_id: UUID


class UserProfileUpdate(BaseModel):
    """Schema para atualizar perfil"""
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    skill_level: Optional[str] = None
    preferred_wind_direction: Optional[str] = None
    preferred_wave_height_min: Optional[float] = None
    preferred_wave_height_max: Optional[float] = None
    preferred_time_window: Optional[str] = None


# ============================================================================
# USER PREFERENCES MODELS
# ============================================================================

class UserPreferencesBase(BaseModel):
    """Base model para preferências"""
    favorite_beaches: List[str] = []
    preferred_conditions: List[str] = []
    notification_frequency: str = "daily"
    email_notifications: bool = True
    push_notifications: bool = False


class UserPreferences(UserPreferencesBase):
    """Modelo completo de preferências"""
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class UserPreferencesCreate(UserPreferencesBase):
    """Schema para criar preferências"""
    user_id: UUID


class UserPreferencesUpdate(BaseModel):
    """Schema para atualizar preferências"""
    favorite_beaches: Optional[List[str]] = None
    preferred_conditions: Optional[List[str]] = None
    notification_frequency: Optional[str] = None
    email_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None


# ============================================================================
# BEACH MODELS
# ============================================================================

class BeachBase(BaseModel):
    """Base model para praia"""
    name: str
    description: Optional[str] = None
    latitude: float
    longitude: float
    orientation: Optional[float] = None
    country: Optional[str] = None
    region: Optional[str] = None
    best_season: Optional[str] = None
    difficulty_level: Optional[str] = Field(
        None, description="beginner | intermediate | advanced"
    )


class Beach(BeachBase):
    """Modelo completo de praia"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class BeachCreate(BeachBase):
    """Schema para criar praia"""
    pass


class BeachUpdate(BaseModel):
    """Schema para atualizar praia"""
    name: Optional[str] = None
    description: Optional[str] = None
    orientation: Optional[float] = None
    best_season: Optional[str] = None
    difficulty_level: Optional[str] = None


# ============================================================================
# FORECAST MODELS
# ============================================================================

class ForecastBase(BaseModel):
    """Base model para previsão"""
    beach_id: int
    wave_height: float
    wave_period: Optional[float] = None
    wind_speed: Optional[float] = None
    wind_direction: Optional[float] = None
    wave_direction: Optional[float] = None
    condition: Optional[str] = Field(
        None, description="poor | fair | good | excellent"
    )
    forecast_time: datetime
    tide_height: Optional[float] = None
    temperature: Optional[float] = None
    swell_direction: Optional[float] = None
    swell_height: Optional[float] = None
    data_source: str = "stormglass"


class Forecast(ForecastBase):
    """Modelo completo de previsão"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ForecastCreate(ForecastBase):
    """Schema para criar previsão"""
    pass


class ForecastUpdate(BaseModel):
    """Schema para atualizar previsão"""
    condition: Optional[str] = None
    wave_height: Optional[float] = None
    wind_speed: Optional[float] = None


# ============================================================================
# SAVED FORECAST MODELS
# ============================================================================

class SavedForecastBase(BaseModel):
    """Base model para previsão salva"""
    user_id: UUID
    beach_id: int
    forecast_id: int
    notes: Optional[str] = None


class SavedForecast(SavedForecastBase):
    """Modelo completo de previsão salva"""
    id: int
    saved_at: datetime
    
    class Config:
        from_attributes = True


class SavedForecastCreate(SavedForecastBase):
    """Schema para salvar previsão"""
    pass


# ============================================================================
# CHAT MESSAGE MODELS
# ============================================================================

class ChatMessageBase(BaseModel):
    """Base model para mensagem de chat"""
    user_id: UUID
    message_text: str
    response_text: Optional[str] = None
    beach_id: Optional[int] = None
    used_location: Optional[dict] = None
    used_date: Optional[str] = None
    orientation: Optional[dict] = None
    best_windows: Optional[list] = None


class ChatMessage(ChatMessageBase):
    """Modelo completo de mensagem"""
    id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    """Schema para criar mensagem"""
    user_id: UUID
    message_text: str
    beach_id: Optional[int] = None


class ChatMessageResponse(ChatMessageBase):
    """Schema de resposta de chat"""
    id: UUID
    created_at: datetime
