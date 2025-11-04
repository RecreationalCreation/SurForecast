"""
Unit tests for BeachOrientationService (refactored)

Tests the PURE orientation calculation functionality.
Geographic name resolution is tested separately in test_osm_beach_resolver.py
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.services.beachOrientationService import BeachOrientation


@pytest.fixture
def orientation_service():
    """Create BeachOrientation instance"""
    return BeachOrientation()


@pytest.fixture
def mock_coastline_elements():
    """Mock Overpass API coastline response"""
    return [
        {
            "type": "way",
            "id": 123456,
            "geometry": [
                {"lat": 37.0865, "lon": -8.7300},
                {"lat": 37.0869, "lon": -8.7293},
                {"lat": 37.0875, "lon": -8.7285},
            ]
        },
        {
            "type": "way",
            "id": 123457,
            "geometry": [
                {"lat": 37.0875, "lon": -8.7285},
                {"lat": 37.0880, "lon": -8.7280},
            ]
        }
    ]


class TestBeachOrientationService:
    """Test suite for BeachOrientationService"""
    
    def test_resolve_orientation_from_coords_success(
        self,
        orientation_service,
        mock_coastline_elements
    ):
        """Test successful orientation calculation"""
        with patch.object(
            orientation_service,
            '_overpass_query_coastline',
            return_value=mock_coastline_elements
        ):
            with patch.object(
                orientation_service,
                '_is_point_water',
                side_effect=[True, False]  # First point is water, second is land
            ):
                result = orientation_service.resolve_orientation_from_coords(
                    37.0869,
                    -8.7293
                )
                
                assert result is not None
                assert "facing_azimuth" in result
                assert "confidence" in result
                assert result["confidence"] in ["high", "medium", "low"]
                
                if result["facing_azimuth"] is not None:
                    assert 0 <= result["facing_azimuth"] <= 360
    
    def test_resolve_orientation_no_coastline_found(self, orientation_service):
        """Test handling when no coastline is found"""
        with patch.object(
            orientation_service,
            '_overpass_query_coastline',
            return_value=[]
        ):
            result = orientation_service.resolve_orientation_from_coords(
                37.0869,
                -8.7293
            )
            
            assert result["facing_azimuth"] is None
            assert result["confidence"] == "low"
    
    def test_resolve_orientation_cannot_compute_tangent(
        self,
        orientation_service,
        mock_coastline_elements
    ):
        """Test handling when tangent cannot be computed"""
        with patch.object(
            orientation_service,
            '_overpass_query_coastline',
            return_value=mock_coastline_elements
        ):
            with patch.object(
                orientation_service,
                '_closest_segment_point_and_tangent',
                return_value=None
            ):
                result = orientation_service.resolve_orientation_from_coords(
                    37.0869,
                    -8.7293
                )
                
                assert result["facing_azimuth"] is None
                assert result["confidence"] == "low"
    
    def test_resolve_orientation_high_confidence(
        self,
        orientation_service,
        mock_coastline_elements
    ):
        """Test high confidence orientation (small search radius)"""
        # Set small search radius for high confidence
        orientation_service.search_radii = [100, 300, 500]
        
        with patch.object(
            orientation_service,
            '_overpass_query_coastline',
            return_value=mock_coastline_elements
        ):
            with patch.object(
                orientation_service,
                '_is_point_water',
                side_effect=[True, False]
            ):
                result = orientation_service.resolve_orientation_from_coords(
                    37.0869,
                    -8.7293
                )
                
                # Should use smallest radius (100m) and have high confidence
                assert result["confidence"] == "high"
    
    def test_resolve_orientation_medium_confidence(
        self,
        orientation_service,
        mock_coastline_elements
    ):
        """Test medium confidence orientation (medium search radius)"""
        orientation_service.search_radii = [100, 500, 1000]
        
        with patch.object(
            orientation_service,
            '_overpass_query_coastline',
            side_effect=[[], mock_coastline_elements]  # First fails, second succeeds
        ):
            with patch.object(
                orientation_service,
                '_is_point_water',
                side_effect=[True, False]
            ):
                result = orientation_service.resolve_orientation_from_coords(
                    37.0869,
                    -8.7293
                )
                
                # Should use 500m radius and have medium confidence
                assert result["confidence"] == "medium"
    
    def test_resolve_orientation_low_confidence_ambiguous_water(
        self,
        orientation_service,
        mock_coastline_elements
    ):
        """Test low confidence when both sides are water or both are land"""
        with patch.object(
            orientation_service,
            '_overpass_query_coastline',
            return_value=mock_coastline_elements
        ):
            with patch.object(
                orientation_service,
                '_is_point_water',
                # Enough values for initial check + 3 retries (2 values per retry)
                side_effect=[True, True] * 4  # All checks return same (water/water)
            ):
                result = orientation_service.resolve_orientation_from_coords(
                    37.0869,
                    -8.7293
                )
                
                # Should have low confidence when sides are ambiguous
                assert result["confidence"] == "low"
    
    def test_bearing_between_calculation(self, orientation_service):
        """Test bearing calculation between two points"""
        # Praia da Luz coordinates
        lat1, lon1 = 37.0869, -8.7293
        # Point roughly to the west
        lat2, lon2 = 37.0869, -8.8000
        
        bearing = orientation_service._bearing_between(lat1, lon1, lat2, lon2)
        
        # Should be approximately 270 degrees (west)
        assert 260 <= bearing <= 280
    
    def test_project_point(self, orientation_service):
        """Test point projection along an azimuth"""
        lat, lon = 37.0869, -8.7293
        azimuth = 90  # East
        distance = 1000  # 1km
        
        new_lat, new_lon = orientation_service._project_point(lat, lon, azimuth, distance)
        
        # New longitude should be greater (going east)
        assert new_lon > lon
        # Latitude should be approximately the same (going east)
        assert abs(new_lat - lat) < 0.001
    
    def test_calculate_bbox(self, orientation_service):
        """Test bounding box calculation"""
        lat, lon = 37.0869, -8.7293
        radius_m = 1000
        
        south, west, north, east = orientation_service._calculate_bbox(lat, lon, radius_m)
        
        # Check bounds are correct
        assert south < lat < north
        assert west < lon < east
        # Approximate size check
        assert (north - south) * 111000 <= radius_m * 2 + 100  # Allow small margin
    
    def test_elements_to_linestrings(self, orientation_service, mock_coastline_elements):
        """Test conversion of Overpass elements to LineStrings"""
        linestrings = orientation_service._elements_to_linestrings(mock_coastline_elements)
        
        assert len(linestrings) == 2
        assert all(ls.length > 0 for ls in linestrings)
    
    def test_elements_to_linestrings_empty(self, orientation_service):
        """Test handling of empty elements"""
        linestrings = orientation_service._elements_to_linestrings([])
        
        assert linestrings == []
    
    def test_analyze_nearby_elements_water_indicators(self, orientation_service):
        """Test water detection with water indicators"""
        elements = [
            {
                "tags": {
                    "natural": "water",
                    "water": "sea"
                }
            }
        ]
        
        is_water = orientation_service._analyze_nearby_elements(elements)
        
        assert is_water is True
    
    def test_analyze_nearby_elements_land_indicators(self, orientation_service):
        """Test water detection with land indicators"""
        elements = [
            {
                "tags": {
                    "landuse": "residential",
                    "building": "yes"
                }
            }
        ]
        
        is_water = orientation_service._analyze_nearby_elements(elements)
        
        assert is_water is False
    
    def test_analyze_nearby_elements_mixed(self, orientation_service):
        """Test water detection with mixed indicators"""
        elements = [
            {
                "tags": {
                    "natural": "water"
                }
            },
            {
                "tags": {
                    "landuse": "residential"
                }
            }
        ]
        
        is_water = orientation_service._analyze_nearby_elements(elements)
        
        # Has land, should return False
        assert is_water is False
    
    def test_analyze_nearby_elements_empty(self, orientation_service):
        """Test water detection with no elements (open ocean)"""
        elements = []
        
        # Empty elements list passed to analyze (should not happen, but handle gracefully)
        # This would be after _is_point_water already determined no elements exist
        # Just ensure method doesn't crash
        is_water = orientation_service._analyze_nearby_elements(elements)
        
        # Ambiguous case: assume water
        assert is_water is True


class TestBeachOrientationHelpers:
    """Test helper methods"""
    
    def test_closest_segment_point_and_tangent(self, orientation_service):
        """Test finding closest segment and tangent"""
        from shapely.geometry import LineString
        
        lines = [
            LineString([(-8.73, 37.08), (-8.729, 37.087), (-8.728, 37.088)])
        ]
        
        result = orientation_service._closest_segment_point_and_tangent(
            lines,
            37.0869,
            -8.7293
        )
        
        assert result is not None
        proj_point, tangent_point = result
        assert len(proj_point) == 2  # (lat, lon)
        assert len(tangent_point) == 2  # (lat, lon)
    
    def test_closest_segment_no_lines(self, orientation_service):
        """Test handling when no lines are provided"""
        result = orientation_service._closest_segment_point_and_tangent(
            [],
            37.0869,
            -8.7293
        )
        
        assert result is None
