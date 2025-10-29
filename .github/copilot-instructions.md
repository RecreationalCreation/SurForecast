## SurForecast — Copilot instructions for code edits

Keep guidance short and specific to this repo. Reference the files below when making changes.

## Project idea & goals 🏄‍♂️

SurfForecast – Development Copilot Instructions

Objetivo:
Desenvolver um assistente de surf global que fornece previsões determinísticas e personalizadas, usando dados reais (Stormglass, OSM).
O sistema aprende o perfil do usuário e adapta as recomendações conforme suas preferências de surf.

Stack principal (resumo):
- Backend: FastAPI (Python 3.11, async, httpx)
- Frontend: React + TypeScript + Vite + Tailwind + TanStack Query
- Banco de Dados: PostgreSQL (principal) — SQLite apenas para testes locais
- APIs externas: Stormglass, Nominatim, Overpass (OSM)
- Hospedagem sugerida: Supabase, Render ou Neon

Princípios chave:
- Determinístico primeiro, IA depois — LLMs formam textos, não lógica.
- Persistir dados, não apenas cachear: praias, previsões e perfis no BD.
- Personalização real: usuário define preferências (tipo de surf, tamanho de onda, vento, nível) e as recomendações se ajustam.
- Separação clara de responsabilidades: orientação → previsão → pontuação → chat.
- Privacidade e atribuição: cumprir GDPR e sempre creditar “© OpenStreetMap contributors”.

Arquitetura proposta (módulos principais):
- /api/beach/resolve — busca geometria da praia (Nominatim + Overpass), calcula azimute e persiste em `Beach`.
- /api/forecast — coleta Stormglass → normaliza (swell, vento, maré) → gera Forecast com pontuação base e persiste em `Forecast`.
- /api/user/profile — CRUD de preferências do usuário (ex.: surf_style, preferred_wave, wind_tolerance, skill_level) para personalização.
- /api/chat/ask — interpreta pergunta, obtém dados, aplica perfil e responde de forma curta e objetiva.

Pontuação (exemplo simplificado):
FinalScore = BaseScore * PersonalizationFactor
- BaseScore: dado físico puro (swell, vento, maré).
- PersonalizationFactor: multiplicador derivado do perfil do usuário.

Banco de dados (modelo sugerido):
- User, UserProfile (preferências), Beach (azimute), Forecast (salvo + pontuação)
- Recomendado: PostgreSQL + SQLAlchemy async + Alembic

Frontend UX notes:
- Interface tipo chat (foco surf).
- Mapa (react-leaflet) para escolher praias.
- Cards de previsão com pontuação e explicação curta.

Comportamento esperado (regras):
- Respostas baseadas em dados reais — sem “adivinhação”.
- Dados persistidos (não apenas cache temporário).
- Pontuação e recomendações personalizadas ao perfil do usuário.
- Código modular, assíncrono e testável.

Resumo rápido (antes → depois):
- Cache temporário → Dados persistidos
- Forecast genérico → Forecast personalizado
- SQLite simples → PostgreSQL escalável
- Sem perfil → Perfil dinâmico do usuário
- Chat informativo → Assistente de surf adaptável

Nota: Esta estrutura é uma referência. O agente pode sugerir arquiteturas alternativas quando fizer sentido (por exemplo, filas para tarefas de fetch em larga escala, armazenamento de séries temporais separado, ou micro-serviços para pontuação).

---

## Big picture
  - Backend is a small FastAPI service in `backend/app/` exposing two API groups:
    - Forecast endpoints: `backend/app/api/forecastApi.py` -> uses `ForecastService` (`backend/app/services/forecastService.py`).
    - Beach/orientation endpoints: `backend/app/api/beachOrientationApi.py` -> uses `BeachOrientation` (`backend/app/services/beachOrientationService.py`).
  - Data models are pydantic schemas under `backend/app/schemas/` (e.g. `ForecastRequest`, `ForecastResponse`, `ForecastPoint`, `OrientationRequest`, `OrientationResponse`).
  - Configuration is centralized in `backend/app/config.py` through `get_settings()`; environment variables (and `.env`) drive thresholds and external endpoints.

## Key integration points
  - Stormglass API: controlled by `stormglass_url`, `stormglass_key` in `config.py`. Service code uses `httpx` (synchronous client inside `ForecastService.fetch_raw`).
  - Overpass API (coastline queries): used by `BeachOrientation._overpass_query_coastline()`; timeouts and radii are in `config.py`.
  - Geospatial libs: `shapely` and `pyproj` (Geod) are used heavily in orientation math; prefer using existing helper methods in `BeachOrientation`.

## Conventions and patterns to preserve
  - Services are instantiated and then called via a single orchestration method: e.g. instantiate `ForecastService(...); service.generate()` returns a `ForecastResponse` model. Preserve this contract.
  - Stormglass source selection: `_pick_source_value()` prefers sources in order (noaa > meteo > sg) — keep that priority when changing normalization.
  - Categorization must remain objective and driven by thresholds from `config.py` (wave height/period/wind speed labels and thresholds). Avoid reintroducing subjective 'quality' scoring inside service methods.
  - APIs are thin wrappers: they convert service outputs (sometimes dicts) into pydantic response models. If changing service return types, update the API mapping accordingly (see `beachOrientationApi.resolve_beach` mapping to `OrientationResponse`).
  - Backwards-compatible module-level helpers are present (e.g. `resolve_beach_orientation()` wrapper) — keep them or provide equivalent wrappers when refactoring.

## Tests & developer workflow
  - Run tests from `backend/` (pytest ini config lives at `backend/pytest.ini` which sets `pythonpath = .`).
  - Typical local setup (Windows PowerShell):
    ```powershell
    cd backend
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e .[dev]
    uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
    pytest -q
    ```
  - Tests use monkeypatching for httpx requests; prefer updating fixtures in `backend/tests/conftest.py` when adding upstream API mocks.

## What to look at for common edits
  - To change forecast normalization/categorization: edit `backend/app/services/forecastService.py` and update `backend/app/schemas/forecastSchema.py` if you add/rename fields.
  - To modify coastline logic: edit `backend/app/services/beachOrientationService.py` and keep the public `resolve(lat, lon)` contract intact.
  - To change configuration values or add new thresholds: update `backend/app/config.py` and ensure validators/apis are coherent.

## Small examples (copy-paste safe)
  - Preserve source priority when extracting numeric values:
    - See `ForecastService._pick_source_value()` in `backend/app/services/forecastService.py` (noaa > meteo > sg > fallback).
  - When returning orientation from service to API, map dict -> pydantic model explicitly (see `beachOrientationApi.resolve_beach`).

## Do NOT change without tests
  - Public method signatures for `ForecastService.generate()` and `BeachOrientation.resolve()` — many callers/tests rely on them.
  - `config.get_settings()` behavior (env file location and property names) — tests construct Settings via this helper.

If anything above is unclear or you want the agent to add repo-specific automated prompts (e.g., PR checklist, test scaffolding), tell me which area to expand and I will iterate.
