"""
Supabase Client Wrapper

Este módulo fornece uma abstração sobre o SDK do Supabase,
facilitando operações CRUD e integrações com o backend.

Uso:
    supabase = SupabaseClient(url, key)
    
    # Buscar previsões
    forecasts = await supabase.get_forecasts(beach_id=1)
    
    # Inserir novo registro
    await supabase.insert_forecast(data={...})
    
    # Com mock (para testes)
    mock_client = SupabaseClient(url, key, use_mock=True)
"""

import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

try:
    from supabase import create_client, Client
except ImportError:
    # Se supabase não estiver instalado, criar dummy
    Client = None

logger = logging.getLogger(__name__)


class SupabaseClientError(Exception):
    """Erro genérico do Supabase Client"""
    pass


class SupabaseClient:
    """
    Wrapper sobre Supabase Client para operações de banco de dados.
    
    Suporta modo mock para testes sem conectar ao banco real.
    """
    
    def __init__(
        self,
        url: Optional[str] = None,
        key: Optional[str] = None,
        use_mock: bool = False,
    ):
        """
        Inicializa o cliente Supabase.
        
        Args:
            url: URL do projeto Supabase (padrão: SUPABASE_URL env var)
            key: Chave API do Supabase (padrão: SUPABASE_KEY env var)
            use_mock: Se True, usa dados fake para testes
        """
        self.use_mock = use_mock
        self.client = None
        
        if not use_mock:
            # Usar credenciais do env se não fornecidas
            url = url or os.getenv("SUPABASE_URL")
            key = key or os.getenv("SUPABASE_KEY")
            
            if not url or not key:
                raise SupabaseClientError(
                    "SUPABASE_URL e SUPABASE_KEY não configuradas. "
                    "Configure via env vars ou passe como argumentos."
                )
            
            if Client is None:
                raise SupabaseClientError(
                    "Pacote 'supabase' não instalado. "
                    "Execute: pip install supabase"
                )
            
            self.client = create_client(url, key)
            logger.info(f"✅ Cliente Supabase conectado: {url}")
        else:
            logger.info("⚠️  Modo MOCK ativado - usando dados fake")
    
    # ========================================================================
    # BEACHES OPERATIONS
    # ========================================================================
    
    async def get_beaches(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Busca todas as praias"""
        if self.use_mock:
            return self._mock_beaches()
        
        try:
            response = self.client.table("beaches").select().limit(limit).execute()
            return response.data
        except Exception as e:
            logger.error(f"Erro ao buscar praias: {e}")
            raise SupabaseClientError(f"Falha ao buscar praias: {e}")
    
    async def get_beach(self, beach_id: int) -> Dict[str, Any]:
        """Busca uma praia específica"""
        if self.use_mock:
            beaches = self._mock_beaches()
            return next((b for b in beaches if b["id"] == beach_id), None)
        
        try:
            response = (
                self.client.table("beaches")
                .select()
                .eq("id", beach_id)
                .single()
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Erro ao buscar praia {beach_id}: {e}")
            raise SupabaseClientError(f"Falha ao buscar praia: {e}")
    
    async def insert_beach(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insere nova praia"""
        if self.use_mock:
            return {**data, "id": 999}
        
        try:
            response = self.client.table("beaches").insert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Erro ao inserir praia: {e}")
            raise SupabaseClientError(f"Falha ao inserir praia: {e}")
    
    async def get_beach_by_coordinates(self, lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """
        Busca uma praia por coordenadas exatas (latitude e longitude).
        
        Args:
            lat: Latitude
            lon: Longitude
        
        Returns:
            Dados da praia encontrada ou None
        """
        if self.use_mock:
            beaches = self._mock_beaches()
            return next((b for b in beaches if b["latitude"] == lat and b["longitude"] == lon), None)
        
        try:
            response = (
                self.client.table("beaches")
                .select()
                .eq("latitude", lat)
                .eq("longitude", lon)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Erro ao buscar praia por coordenadas: {e}")
            return None
    
    async def get_beach_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Busca uma praia pelo nome (exact match).
        
        Args:
            name: Nome da praia
        
        Returns:
            Dados da praia encontrada ou None
        """
        if self.use_mock:
            beaches = self._mock_beaches()
            return next((b for b in beaches if b.get("name") == name), None)
        
        try:
            response = (
                self.client.table("beaches")
                .select()
                .eq("name", name)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Erro ao buscar praia por nome: {e}")
            return None
    
    # ========================================================================
    # FORECASTS OPERATIONS
    # ========================================================================
    
    async def get_forecasts(
        self,
        beach_id: Optional[int] = None,
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Busca previsões com filtros opcionais.
        
        Args:
            beach_id: ID da praia (opcional)
            limit: Limite de registros
            start_time: Hora de início (opcional)
            end_time: Hora de fim (opcional)
        """
        if self.use_mock:
            return self._mock_forecasts(beach_id)
        
        try:
            query = self.client.table("forecasts").select()
            
            if beach_id:
                query = query.eq("beach_id", beach_id)
            
            if start_time:
                query = query.gte("forecast_time", start_time.isoformat())
            
            if end_time:
                query = query.lte("forecast_time", end_time.isoformat())
            
            response = query.limit(limit).execute()
            return response.data
        except Exception as e:
            logger.error(f"Erro ao buscar previsões: {e}")
            raise SupabaseClientError(f"Falha ao buscar previsões: {e}")
    
    async def insert_forecast(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insere nova previsão"""
        if self.use_mock:
            return {**data, "id": 999}
        
        try:
            response = self.client.table("forecasts").insert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Erro ao inserir previsão: {e}")
            raise SupabaseClientError(f"Falha ao inserir previsão: {e}")
    
    # ========================================================================
    # USERS OPERATIONS
    # ========================================================================
    
    async def get_user(self, user_id: str) -> Dict[str, Any]:
        """Busca um usuário por ID"""
        if self.use_mock:
            return self._mock_user(user_id)
        
        try:
            response = (
                self.client.table("users")
                .select()
                .eq("id", user_id)
                .single()
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Erro ao buscar usuário: {e}")
            raise SupabaseClientError(f"Falha ao buscar usuário: {e}")
    
    async def insert_user(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insere novo usuário"""
        if self.use_mock:
            import uuid
            return {**data, "id": str(uuid.uuid4())}
        
        try:
            response = self.client.table("users").insert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Erro ao inserir usuário: {e}")
            raise SupabaseClientError(f"Falha ao inserir usuário: {e}")
    
    # ========================================================================
    # USER PREFERENCES
    # ========================================================================
    
    async def get_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """Busca preferências de um usuário"""
        if self.use_mock:
            return self._mock_user_preferences(user_id)
        
        try:
            response = (
                self.client.table("user_preferences")
                .select()
                .eq("user_id", user_id)
                .single()
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Erro ao buscar preferências: {e}")
            raise SupabaseClientError(f"Falha ao buscar preferências: {e}")
    
    async def upsert_user_preferences(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Atualiza ou insere preferências de usuário"""
        if self.use_mock:
            return {**data, "user_id": user_id}
        
        try:
            data["user_id"] = user_id
            response = (
                self.client.table("user_preferences")
                .upsert(data)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Erro ao salvar preferências: {e}")
            raise SupabaseClientError(f"Falha ao salvar preferências: {e}")
    
    # ========================================================================
    # GENERIC OPERATIONS
    # ========================================================================
    
    async def query_table(
        self,
        table_name: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Operação genérica para buscar dados de qualquer tabela.
        
        Args:
            table_name: Nome da tabela
            filters: Dicionário de filtros {coluna: valor}
            limit: Limite de registros
        """
        if self.use_mock:
            return []
        
        try:
            query = self.client.table(table_name).select()
            
            if filters:
                for key, value in filters.items():
                    query = query.eq(key, value)
            
            response = query.limit(limit).execute()
            return response.data
        except Exception as e:
            logger.error(f"Erro ao buscar {table_name}: {e}")
            raise SupabaseClientError(f"Falha ao buscar {table_name}: {e}")
    
    # ========================================================================
    # MOCK DATA (para testes)
    # ========================================================================
    
    @staticmethod
    def _mock_beaches() -> List[Dict[str, Any]]:
        """Retorna praias fake para testes"""
        return [
            {
                "id": 1,
                "name": "Praia da Costa da Caparica",
                "latitude": 38.6,
                "longitude": -9.2,
                "orientation": 90.0,
                "country": "Portugal",
                "region": "Setúbal",
                "difficulty_level": "beginner",
            },
            {
                "id": 2,
                "name": "Praia de Guincho",
                "latitude": 38.76,
                "longitude": -9.48,
                "orientation": 180.0,
                "country": "Portugal",
                "region": "Cascais",
                "difficulty_level": "advanced",
            },
        ]
    
    @staticmethod
    def _mock_forecasts(beach_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Retorna previsões fake para testes"""
        forecasts = [
            {
                "id": 1,
                "beach_id": 1,
                "wave_height": 1.5,
                "wave_period": 8.0,
                "wind_speed": 15.0,
                "wind_direction": 270.0,
                "condition": "good",
                "forecast_time": datetime.now(timezone.utc).isoformat(),
            },
            {
                "id": 2,
                "beach_id": 2,
                "wave_height": 2.5,
                "wave_period": 10.0,
                "wind_speed": 20.0,
                "wind_direction": 180.0,
                "condition": "excellent",
                "forecast_time": datetime.now(timezone.utc).isoformat(),
            },
        ]
        
        if beach_id:
            return [f for f in forecasts if f["beach_id"] == beach_id]
        return forecasts
    
    @staticmethod
    def _mock_user(user_id: str) -> Dict[str, Any]:
        """Retorna usuário fake para testes"""
        return {
            "id": user_id,
            "email": "test@example.com",
            "username": "testuser",
            "full_name": "Test User",
            "role": "user",
            "is_active": True,
        }
    
    @staticmethod
    def _mock_user_preferences(user_id: str) -> Dict[str, Any]:
        """Retorna preferências fake para testes"""
        return {
            "id": "pref-001",
            "user_id": user_id,
            "favorite_beaches": ["1", "2"],
            "preferred_conditions": ["good", "excellent"],
            "notification_frequency": "daily",
            "email_notifications": True,
        }
