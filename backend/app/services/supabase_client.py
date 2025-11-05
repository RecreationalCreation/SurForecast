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
    
Nota sobre mocks:
    Os dados de teste são definidos em conftest.py usando fixtures e factories.
    O SupabaseClient com use_mock=True retorna dados simples do mock_provider.
"""

import os
import logging
from typing import Optional, List, Dict, Any, Callable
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


class MockDataProvider:
    """
    Provedor simples de dados fake para testes.
    
    Pode ser substituído por um object com a mesma interface nos testes.
    Interface esperada:
        - get_beaches() -> List[Dict]
        - get_beach(beach_id) -> Dict | None
        - get_forecasts(beach_id) -> List[Dict]
        - get_user(user_id) -> Dict
        - get_user_preferences(user_id) -> Dict
    """
    pass


class SupabaseClient:
    """
    Wrapper sobre Supabase Client para operações de banco de dados.
    
    Suporta modo mock para testes sem conectar ao banco real.
    Em modo mock, usa um mock_provider passado ou cria um padrão.
    """
    
    def __init__(
        self,
        url: Optional[str] = None,
        key: Optional[str] = None,
        use_mock: bool = False,
        mock_provider: Optional[Any] = None,
    ):
        """
        Inicializa o cliente Supabase.
        
        Args:
            url: URL do projeto Supabase (padrão: SUPABASE_URL env var)
            key: Chave API do Supabase (padrão: SUPABASE_KEY env var)
            use_mock: Se True, usa dados fake para testes
            mock_provider: Objeto que fornece dados fake. Se None e use_mock=True,
                          cria um MockDataProvider padrão. Deve implementar os métodos
                          necessários (get_beaches, get_beach, etc.)
        """
        self.use_mock = use_mock
        self.client = None
        self.mock_provider = mock_provider
        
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
            logger.info("⚠️  Modo MOCK ativado - usando mock_provider")
    
    # ========================================================================
    # BEACHES OPERATIONS
    # ========================================================================
    
    async def get_beaches(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Busca todas as praias"""
        if self.use_mock:
            result = self.mock_provider.get_beaches() if self.mock_provider else []
            return result[:limit]
        
        try:
            response = self.client.table("beaches").select().limit(limit).execute()
            return response.data
        except Exception as e:
            logger.error(f"Erro ao buscar praias: {e}")
            raise SupabaseClientError(f"Falha ao buscar praias: {e}")
    
    async def get_beach(self, beach_id: int) -> Dict[str, Any]:
        """Busca uma praia específica"""
        if self.use_mock:
            return self.mock_provider.get_beach(beach_id) if self.mock_provider else None
        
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
            if self.mock_provider and hasattr(self.mock_provider, 'get_beach_by_coordinates'):
                return self.mock_provider.get_beach_by_coordinates(lat, lon)
            return None
        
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
        Busca uma praia pelo nome com estratégia flexível:
        1. Tenta exact match primeiro
        2. Se não encontrar, tenta busca parcial (ILIKE)
        
        Usado para verificar se a praia já existe no database antes de consultar OSM.
        
        Args:
            name: Nome da praia (pode ser nome completo ou parcial)
        
        Returns:
            Dict com dados da praia: {id, name, lat, lon, country, region, 
                                      facing_azimuth, confidence, osm_id, created_at}
            None se não encontrado
        
        Examples:
            - "Praia de Carcavelos" → encontra "Praia de Carcavelos" (exact)
            - "Carcavelos" → encontra "Praia de Carcavelos" (partial)
            - "carcavelos" → encontra "Praia de Carcavelos" (case-insensitive)
        """
        if self.use_mock:
            if self.mock_provider and hasattr(self.mock_provider, 'get_beach_by_name'):
                return self.mock_provider.get_beach_by_name(name)
            return None
        
        try:
            # 1️⃣ EXACT MATCH (mais rápido, usa índice)
            response = (
                self.client.table("beaches")
                .select("*")
                .eq("name", name)
                .limit(1)
                .execute()
            )
            
            if response.data and len(response.data) > 0:
                logger.debug(f"[DB] Beach found (exact match): {name}")
                return response.data[0]
            
            # 2️⃣ PARTIAL MATCH (case-insensitive, busca dentro do nome)
            # ILIKE = case-insensitive LIKE no PostgreSQL
            response = (
                self.client.table("beaches")
                .select("*")
                .ilike("name", f"%{name}%")
                .limit(1)
                .execute()
            )
            
            if response.data and len(response.data) > 0:
                logger.debug(f"[DB] Beach found (partial match): {name} → {response.data[0]['name']}")
                return response.data[0]
            
            logger.debug(f"[DB] Beach not found: {name}")
            return None
            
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
            result = self.mock_provider.get_forecasts(beach_id) if self.mock_provider else []
            return result[:limit]
        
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
    
    async def delete_forecasts_by_beach(self, beach_id: int) -> int:
        """
        Deleta todas as previsões não salvas (is_saved=FALSE) de uma praia.
        Usado antes de fazer refresh das previsões.
        
        Args:
            beach_id: ID da praia
        
        Returns:
            Número de previsões deletadas
        """
        if self.use_mock:
            return 0
        
        try:
            response = (
                self.client.table("forecasts")
                .delete()
                .eq("beach_id", beach_id)
                .eq("is_saved", False)
                .execute()
            )
            
            deleted_count = len(response.data) if response.data else 0
            logger.info(f"[DB] Deleted {deleted_count} unsaved forecasts for beach_id={beach_id}")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Erro ao deletar previsões da praia {beach_id}: {e}")
            raise SupabaseClientError(f"Falha ao deletar previsões: {e}")
    
    async def get_forecasts_by_beach_today(self, beach_id: int) -> List[Dict[str, Any]]:
        """
        Busca previsões de uma praia criadas hoje (DATE(created_at) = TODAY).
        Usado para verificar se existe cache válido.
        
        Args:
            beach_id: ID da praia
        
        Returns:
            Lista de previsões criadas hoje, ordenadas por forecast_time
            Lista vazia se não houver cache
        """
        if self.use_mock:
            if self.mock_provider and hasattr(self.mock_provider, 'get_forecasts_by_beach_today'):
                return self.mock_provider.get_forecasts_by_beach_today(beach_id)
            return []
        
        try:
            # Get today's date in UTC
            today = datetime.now(timezone.utc).date()
            today_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
            today_end = datetime.combine(today, datetime.max.time()).replace(tzinfo=timezone.utc)
            
            response = (
                self.client.table("forecasts")
                .select("*")
                .eq("beach_id", beach_id)
                .gte("created_at", today_start.isoformat())
                .lte("created_at", today_end.isoformat())
                .order("forecast_time", desc=False)
                .execute()
            )
            
            forecasts = response.data if response.data else []
            
            if forecasts:
                logger.info(f"[DB] Cache hit: Found {len(forecasts)} forecasts for beach_id={beach_id} from today")
            else:
                logger.info(f"[DB] Cache miss: No forecasts for beach_id={beach_id} from today")
            
            return forecasts
            
        except Exception as e:
            logger.error(f"Erro ao buscar previsões de hoje para praia {beach_id}: {e}")
            raise SupabaseClientError(f"Falha ao buscar previsões de hoje: {e}")
    
    # ========================================================================
    # SAVED FORECASTS OPERATIONS
    # ========================================================================
    
    async def get_saved_forecasts(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Busca todas as previsões salvas de um usuário.
        
        Args:
            user_id: UUID do usuário
        
        Returns:
            Lista de previsões salvas
        """
        if self.use_mock:
            if self.mock_provider and hasattr(self.mock_provider, 'get_saved_forecasts'):
                return self.mock_provider.get_saved_forecasts(user_id)
            return []
        
        try:
            response = (
                self.client.table("saved_forecasts")
                .select("*")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .execute()
            )
            return response.data if response.data else []
        except Exception as e:
            logger.error(f"Erro ao buscar previsões salvas do usuário {user_id}: {e}")
            raise SupabaseClientError(f"Falha ao buscar previsões salvas: {e}")
    
    async def insert_saved_forecast(
        self, user_id: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Insere nova previsão salva.
        
        Args:
            user_id: UUID do usuário
            data: Dados da previsão (beach_id, beach_name, wave_height, etc)
        
        Returns:
            Dados da previsão salva com ID
        """
        if self.use_mock:
            import uuid
            return {**data, "id": str(uuid.uuid4()), "user_id": user_id, "created_at": datetime.now(timezone.utc).isoformat()}
        
        try:
            data["user_id"] = user_id
            data["created_at"] = datetime.now(timezone.utc).isoformat()
            
            response = (
                self.client.table("saved_forecasts")
                .insert(data)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error(f"Erro ao inserir previsão salva: {e}")
            raise SupabaseClientError(f"Falha ao inserir previsão salva: {e}")
    
    async def delete_saved_forecast(self, forecast_id: str, user_id: str) -> bool:
        """
        Deleta uma previsão salva (com validação de propriedade).
        
        Args:
            forecast_id: ID da previsão salva
            user_id: UUID do usuário (para validar que é o dono)
        
        Returns:
            True se deletado, False caso contrário
        """
        if self.use_mock:
            return True
        
        try:
            response = (
                self.client.table("saved_forecasts")
                .delete()
                .eq("id", forecast_id)
                .eq("user_id", user_id)
                .execute()
            )
            
            # Se deletou algo, retorna True
            return len(response.data) > 0 if response.data else False
        except Exception as e:
            logger.error(f"Erro ao deletar previsão salva {forecast_id}: {e}")
            raise SupabaseClientError(f"Falha ao deletar previsão salva: {e}")
    
    # ========================================================================
    # USERS OPERATIONS
    # ========================================================================
    
    async def get_user(self, user_id: str) -> Dict[str, Any]:
        """Busca um usuário por ID"""
        if self.use_mock:
            return self.mock_provider.get_user(user_id) if self.mock_provider else {}
        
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
            return self.mock_provider.get_user_preferences(user_id) if self.mock_provider else {}
        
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
    

