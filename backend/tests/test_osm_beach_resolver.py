"""
Unit tests for OSMBeachResolver service

Tests:
- resolve_beach_name_to_coords() with various scenarios
- resolve_coords_to_location() for reverse geocoding
- Name variation generation
- Result ranking and selection
- Error handling
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
from app.services.osm_beach_resolver import (
    OSMBeachResolver,
    OSMResolutionError
)


@pytest.fixture
def osm_resolver():
    """Create OSMBeachResolver instance"""
    return OSMBeachResolver()


@pytest.fixture
def mock_nominatim_search_response():
    """Mock successful Nominatim search response"""
    return [
        {
            "place_id": 123456,
            "osm_id": 789012,
            "osm_type": "node",
            "display_name": "Praia da Luz, Lagos, Algarve, Portugal",
            "lat": "37.0869",
            "lon": "-8.7293",
            "type": "beach",
            "importance": 0.8,
            "address": {
                "beach": "Praia da Luz",
                "town": "Lagos",
                "state": "Algarve",
                "country": "Portugal"
            }
        },
        {
            "place_id": 234567,
            "osm_id": 890123,
            "osm_type": "way",
            "display_name": "Luz Beach, Lagos, Algarve, Portugal",
            "lat": "37.0870",
            "lon": "-8.7294",
            "type": "coastline",
            "importance": 0.6,
            "address": {
                "beach": "Luz Beach",
                "town": "Lagos",
                "state": "Algarve",
                "country": "Portugal"
            }
        }
    ]


@pytest.fixture
def mock_nominatim_reverse_response():
    """Mock successful Nominatim reverse geocoding response"""
    return {
        "address": {
            "beach": "Praia da Luz",
            "town": "Lagos",
            "state": "Algarve",
            "province": "Faro",
            "country": "Portugal",
            "country_code": "pt"
        }
    }


@pytest.mark.asyncio
class TestOSMBeachResolver:
    """Test suite for OSMBeachResolver"""
    
    async def test_resolve_beach_name_exact_match(
        self,
        osm_resolver,
        mock_nominatim_search_response
    ):
        """Test resolving beach name with exact match"""
        with patch.object(osm_resolver, '_search_nominatim', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = mock_nominatim_search_response
            
            with patch.object(osm_resolver, '_get_location_details', new_callable=AsyncMock) as mock_location:
                mock_location.return_value = {
                    "country": "Portugal",
                    "region": "Algarve"
                }
                
                result = await osm_resolver.resolve_beach_name_to_coords("Praia da Luz")
                
                assert result is not None
                assert result["beach_name"] == "Praia da Luz"
                assert result["lat"] == 37.0869
                assert result["lon"] == -8.7293
                assert result["country"] == "Portugal"
                assert result["region"] == "Algarve"
                assert result["osm_id"] == 789012
                assert result["osm_type"] == "node"
                assert isinstance(result["alternatives"], list)
    
    async def test_resolve_beach_name_fuzzy_match(
        self,
        osm_resolver,
        mock_nominatim_search_response
    ):
        """Test resolving beach name with fuzzy matching"""
        with patch.object(osm_resolver, '_search_nominatim', new_callable=AsyncMock) as mock_search:
            # First variation fails, second succeeds
            mock_search.side_effect = [
                None,  # First try: no results
                mock_nominatim_search_response  # Second try: found
            ]
            
            with patch.object(osm_resolver, '_get_location_details', new_callable=AsyncMock) as mock_location:
                mock_location.return_value = {
                    "country": "Portugal",
                    "region": "Algarve"
                }
                
                result = await osm_resolver.resolve_beach_name_to_coords("Luz")
                
                assert result is not None
                assert "Luz" in result["beach_name"] or "Praia" in result["beach_name"]
                assert mock_search.call_count >= 2
    
    async def test_resolve_beach_name_multiple_variants(self, osm_resolver):
        """Test name variation generation"""
        variations = osm_resolver._generate_name_variations("Luz", country="Portugal")
        
        assert "Luz" in variations
        assert any("beach" in v.lower() for v in variations)
        assert any("praia" in v.lower() for v in variations)
        assert any("Portugal" in v for v in variations)
    
    async def test_resolve_beach_name_caching(
        self,
        osm_resolver,
        mock_nominatim_search_response
    ):
        """Test that results are cached"""
        with patch.object(osm_resolver, '_search_nominatim', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = mock_nominatim_search_response
            
            with patch.object(osm_resolver, '_get_location_details', new_callable=AsyncMock) as mock_location:
                mock_location.return_value = {
                    "country": "Portugal",
                    "region": "Algarve"
                }
                
                # First call
                result1 = await osm_resolver.resolve_beach_name_to_coords("Praia da Luz")
                
                # Second call (should use cache)
                result2 = await osm_resolver.resolve_beach_name_to_coords("Praia da Luz")
                
                assert result1 == result2
                # Should only call API once (first time)
                assert mock_search.call_count == 1
    
    async def test_resolve_beach_name_not_found(self, osm_resolver):
        """Test error handling when beach is not found"""
        with patch.object(osm_resolver, '_search_nominatim', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = None
            
            with pytest.raises(OSMResolutionError) as exc_info:
                await osm_resolver.resolve_beach_name_to_coords("Nonexistent Beach")
            
            assert "Could not resolve" in str(exc_info.value)
    
    async def test_resolve_coords_to_location(
        self,
        osm_resolver,
        mock_nominatim_reverse_response
    ):
        """Test reverse geocoding from coordinates"""
        with patch.object(osm_resolver, '_get_location_details', new_callable=AsyncMock) as mock_location:
            mock_location.return_value = {
                "country": "Portugal",
                "region": "Algarve"
            }
            
            result = await osm_resolver.resolve_coords_to_location(37.0869, -8.7293)
            
            assert result["country"] == "Portugal"
            assert result["region"] == "Algarve"
    
    def test_select_best_match_by_name_similarity(self, osm_resolver):
        """Test result selection based on name similarity"""
        results = [
            {
                "osm_id": 1,
                "display_name": "Praia da Luz, Lagos, Portugal",
                "type": "beach",
                "importance": 0.5,
                "lat": "37.0869",
                "lon": "-8.7293"
            },
            {
                "osm_id": 2,
                "display_name": "Luz Industrial Area, Lagos, Portugal",
                "type": "industrial",
                "importance": 0.7,
                "lat": "37.0900",
                "lon": "-8.7300"
            }
        ]
        
        best = osm_resolver._select_best_match(results, "Praia da Luz")
        
        # Should select the beach, not industrial area
        assert best["osm_id"] == 1
    
    def test_select_best_match_by_type(self, osm_resolver):
        """Test result selection based on place type"""
        results = [
            {
                "osm_id": 1,
                "display_name": "Luz, Lagos, Portugal",
                "type": "village",
                "importance": 0.6,
                "lat": "37.0869",
                "lon": "-8.7293"
            },
            {
                "osm_id": 2,
                "display_name": "Praia da Luz, Lagos, Portugal",
                "type": "beach",
                "importance": 0.5,
                "lat": "37.0870",
                "lon": "-8.7294"
            }
        ]
        
        best = osm_resolver._select_best_match(results, "Luz")
        
        # Should prefer beach type even with lower importance
        assert best["osm_id"] == 2
    
    def test_get_alternatives(self, osm_resolver, mock_nominatim_search_response):
        """Test getting alternative matches"""
        best_match = mock_nominatim_search_response[0]
        
        alternatives = osm_resolver._get_alternatives(
            mock_nominatim_search_response,
            best_match
        )
        
        assert len(alternatives) > 0
        assert len(alternatives) <= 3
        assert all("name" in alt for alt in alternatives)
        assert all("lat" in alt for alt in alternatives)
        assert all("lon" in alt for alt in alternatives)
        # Best match should not be in alternatives
        assert best_match["osm_id"] not in [alt["osm_id"] for alt in alternatives]


@pytest.mark.asyncio
class TestOSMBeachResolverIntegration:
    """Integration tests (can be skipped if OSM API is unavailable)"""
    
    @pytest.mark.skip(reason="Requires live OSM API")
    async def test_resolve_real_beach(self):
        """Test with real OSM API (integration test)"""
        resolver = OSMBeachResolver()
        
        result = await resolver.resolve_beach_name_to_coords(
            "Praia da Luz",
            country="Portugal"
        )
        
        assert result is not None
        assert "Luz" in result["beach_name"]
        assert result["country"] == "Portugal"
        assert 36.0 < result["lat"] < 38.0  # Approximate latitude range
        assert -9.0 < result["lon"] < -8.0  # Approximate longitude range
