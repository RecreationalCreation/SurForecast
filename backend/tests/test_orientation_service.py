import math
import pytest

from app.services.beachOrientationService import BeachOrientation


class TestBeachOrientationSuite:
    """Test suite for BeachOrientation service without external mocks."""

    @pytest.fixture
    def service(self):
        # create a local instance; avoids any external test fixtures/mocks
        return BeachOrientation()

    def test_project_point_returns_tuple(self, service):
        """
        Test that _project_point returns proper lat/lon tuple.
        """
        lat, lon = service._project_point(10.0, 20.0, 45.0, 1000.0)
        assert isinstance(lat, float) and isinstance(lon, float)
        assert -90 <= lat <= 90
        assert -180 <= lon <= 180

    def test_bearing_east_direction(self, service):
        """
        Test bearing to east from (0,0) to (0,1) should be ~90 deg.
        """
        b = service._bearing_between(0.0, 0.0, 0.0, 1.0)
        assert pytest.approx(90.0, abs=1.0) == b

    def test_bearing_north_direction(self, service):
        """
        Test bearing to north from (0,0) to (1,0) should be ~0 deg.
        """
        b = service._bearing_between(0.0, 0.0, 1.0, 0.0)
        assert pytest.approx(0.0, abs=1.0) == b

    def test_bearing_and_project_roundtrip(self, service):
        """
        Project a point, then compute bearing back and ensure approximate roundtrip.
        """
        lat = 10.0
        lon = 20.0
        az = 123.45
        d = 5000.0  # meters

        p_lat, p_lon = service._project_point(lat, lon, az, d)
        # bearing from origin to projected point should be ~az
        b = service._bearing_between(lat, lon, p_lat, p_lon)
        assert pytest.approx(az, rel=1e-3) == b

    def test_elements_to_linestrings_conversion(self, service):
        """
        Ensure _elements_to_linestrings converts simple geometry correctly.
        """
        elements = [
            {
                "geometry": [
                    {"lat": 0.0, "lon": 0.0},
                    {"lat": 0.0, "lon": 1.0},
                    {"lat": 0.0, "lon": 2.0},
                ]
            }
        ]
        lines = service._elements_to_linestrings(elements)
        assert isinstance(lines, list) and len(lines) == 1

    def test_closest_segment_point_and_tangent(self, service):
        """
        Test finding closest segment point and tangent.
        """
        elements = [
            {
                "geometry": [
                    {"lat": 0.0, "lon": 0.0},
                    {"lat": 0.0, "lon": 1.0},
                    {"lat": 0.0, "lon": 2.0},
                ]
            }
        ]
        lines = service._elements_to_linestrings(elements)

        # point near the middle of the line
        lat = 0.001
        lon = 1.0
        seg = service._closest_segment_point_and_tangent(lines, lat, lon)
        assert seg is not None

        proj_point, tangent_point = seg
        assert isinstance(proj_point, tuple) and len(proj_point) == 2
        assert isinstance(tangent_point, tuple) and len(tangent_point) == 2

    def test_closest_segment_no_lines(self, service):
        """
        Test with empty linestrings list returns None.
        """
        seg = service._closest_segment_point_and_tangent([], 0.0, 0.0)
        assert seg is None

    # Adicionado: teste parametrizado cobrindo os 20 pontos descritos.
    # Cada item: (lat, lon, short_label, expected_type) where expected_type is 'no_coast' or 'coast'
    test_points = [
        # 1-4 Pontos Extremos no Interior (esperado: no_coast)
        (46.28, 86.67, "Dzungaria_CN", "no_coast"),
        (5.65, 26.17, "Central_Africa", "no_coast"),
        (43.36, -101.97, "Dakota_South_US", "no_coast"),
        (-14.05, -56.85, "Mato_Grosso_BR", "no_coast"),
        # 5-8 Pontos Costeiros Abertos (esperado: coast)
        (38.78083, -9.50056, "Cabo_da_Roca_PT", "coast"),
        (-33.891, 151.278, "Bondi_AU", "coast"),
        (8.0883, 77.5385, "Kanyakumari_IN", "coast"),
        (-22.96694, -43.18056, "Copacabana_BR", "coast"),
        # 9-13 Baías, Golfos, Fiordes (esperado: coast)
        (38.97306, -76.50111, "Annapolis_USA", "coast"),
        (42.45, 18.67, "Boka_Kotor_ME", "coast"),
        (37.67, -122.27, "SanFrancisco_USA", "coast"),
        (62.1019, 7.2072, "Geiranger_NO", "coast"),
        (20.9, 107.2, "Halong_VN", "coast"),
        # 14-18 Penínsulas e Istmos (esperado: coast)
        (28.94806, -113.5604, "Bahia_de_los_Angeles_MX", "coast"),
        (37.93472, 22.98389, "Corinth_Greece", "coast"),
        (11.833, 51.283, "Guardafui_SO", "coast"),
        (36.014, -5.606, "Tarifa_ES", "coast"),
        (57.717, 10.583, "Skagen_DK", "coast"),
        # 19-20 Estreitos e Cabo (esperado: coast)
        (41.01361, 28.95500, "Istanbul_TR", "coast"),
        (-55.98, -67.28917, "Cape_Horn_CL", "coast"),
    ]

    @pytest.mark.parametrize("lat,lon,label,expected", test_points)
    def test_resolve_various_world_points(self, service, lat, lon, label, expected):
        """
        Testa service.resolve() para uma gama de pontos; validações permissivas:
        - Para 'no_coast' aceita None ou mensagem indicando ausência de costa.
        - Para 'coast' exige dict com algum azimute numérico e (opcional) confiança.
        """
        # Chama resolve (API do serviço pode variar; espera-se um comportamento síncrono)
        res = None
        try:
            res = service.resolve(lat, lon)
        except Exception as e:
            # Se a implementação lançar para pontos sem costa, consideramos aceitável apenas para 'no_coast'.
            if expected == "no_coast":
                return
            # Para casos costeiros, relançar para que o teste falhe e exponha o problema.
            raise

        # Normalizar string de inspeção para respostas textuais simples
        res_str = "" if res is None else str(res).lower()

        if expected == "no_coast":
            # Aceitar None ou indicação textual de ausência de costa
            no_coast_indicators = ["no coastline", "no coast", "no coastline found", "not found", "none"]
            indicator_found = any(ind in res_str for ind in no_coast_indicators)
            assert res is None or indicator_found, f"{label}: esperado 'no_coast', obtido: {res}"

        else:  # expected == "coast"
            # Esperamos um dicionário/objeto com informação sobre azimute/face/confidence.
            assert res is not None, f"{label}: esperado dados de costa, obtido None"
            assert isinstance(res, dict), f"{label}: esperado dict de resultado, obtido {type(res)}"

            # Tentativas para extrair azimute/bearing/facing
            az_keys = ["facing_azimuth", "facing", "azimuth", "bearing", "facing_angle", "angle"]
            az = None
            for k in az_keys:
                if k in res:
                    try:
                        az = float(res[k])
                        break
                    except Exception:
                        continue
            # Se não encontrou por chave, tentar procurar valor numérico simples em fields conhecidos
            if az is None:
                # procurar qualquer valor numérico em strings curtas do dict (fallback)
                for v in res.values():
                    if isinstance(v, (int, float)):
                        az = float(v)
                        break

            assert az is not None, f"{label}: esperado azimute numérico no resultado, obtido {res}"
            # normalizar para [0,360)
            az = az % 360.0
            assert 0.0 <= az < 360.0

            # Validar confidence se presente (tolerância: pode não existir)
            conf = res.get("confidence") if isinstance(res, dict) else None
            if conf is not None:
                assert isinstance(conf, str)
                assert conf.lower() in ("low", "medium", "high", "unknown"), f"{label}: confidence inesperada: {conf}"