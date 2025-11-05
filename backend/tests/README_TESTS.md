"""
Instructions for running tests

This file contains examples of how to run the test suite.
"""

# ============================================================================
# QUICK START
# ============================================================================

# Run all tests:
# pytest

# Run with verbose output:
# pytest -v

# Run specific test file:
# pytest tests/test_saved_forecasts_api.py

# Run specific test:
# pytest tests/test_saved_forecasts_api.py::test_list_saved_forecasts_unauthorized

# ============================================================================
# TEST CATEGORIES
# ============================================================================

# Run only unit tests:
# pytest -m unit

# Run only auth tests:
# pytest -m auth

# Run only rate limit tests:
# pytest -m rate_limit

# Skip slow tests:
# pytest -m "not slow"

# ============================================================================
# COVERAGE REPORT
# ============================================================================

# Generate coverage report:
# pip install pytest-cov
# pytest --cov=app --cov-report=html

# View coverage report:
# open htmlcov/index.html  (or your browser)

# ============================================================================
# DEBUGGING
# ============================================================================

# Run with full output (stop at first failure):
# pytest -x -v

# Show print statements:
# pytest -s

# Debug mode (drop into pdb on failure):
# pytest --pdb

# ============================================================================
# RUNNING IN CI/CD
# ============================================================================

# Run tests with JUnit XML report (for GitHub Actions):
# pytest --junit-xml=test-results.xml

# ============================================================================
# FIXTURE EXAMPLES
# ============================================================================

# The tests use pytest fixtures for:
# - valid_token: Valid JWT token for testing auth
# - auth_headers: Authorization headers with valid token
# - mock_supabase_client: Mock Supabase client
# - saved_forecast_data: Sample forecast data
# - user_profile_data: Sample user profile data

# Fixtures are defined in conftest.py or at the top of each test file

# ============================================================================
# STRUCTURE
# ============================================================================

# test_saved_forecasts_api.py
#   - Tests for GET/POST/DELETE saved forecasts
#   - Schema validation tests
#   - Authentication tests
#   - Error handling tests

# test_user_profile_api.py
#   - Tests for GET/PUT user profile
#   - Tests for GET usage statistics
#   - Preferences validation tests
#   - Error handling tests

# test_rate_limiter.py
#   - Tests for RateLimitStore
#   - Tests for plan limits
#   - Monthly reset tests
#   - Global store persistence tests

# test_auth_service.py
#   - Tests for JWT token validation
#   - Tests for token extraction
#   - Tests for error handling
#   - Full lifecycle tests

# ============================================================================
# MOCKING STRATEGY
# ============================================================================

# For tests that need real HTTP calls:
#   from httpx import AsyncClient
#   async with AsyncClient(app=app, base_url="http://test") as client:
#       response = await client.get("/endpoint")

# For tests that need mocked Supabase:
#   from unittest.mock import AsyncMock, patch
#   mock_supabase = AsyncMock()
#   mock_supabase.get_saved_forecasts.return_value = [...]

# For tests that need mocked JWT:
#   import jwt
#   token = jwt.encode(payload, secret, algorithm="HS256")

# ============================================================================
# ENVIRONMENT VARIABLES FOR TESTS
# ============================================================================

# Tests use mock/test values for:
#   SUPABASE_URL: Not needed (uses mock)
#   SUPABASE_KEY: "test-secret-key" for JWT tests
#   FRONTEND_ORIGIN: Defaults to http://localhost:5173

# Override in test with:
#   import os
#   os.environ["SUPABASE_KEY"] = "test-value"

# Or use pytest fixtures:
#   @pytest.fixture
#   def env():
#       with patch.dict(os.environ, {"SUPABASE_KEY": "test"}):
#           yield

# ============================================================================
# COMMON ISSUES
# ============================================================================

# ImportError: No module named 'app'
#   Solution: Run pytest from backend/ directory, or set PYTHONPATH=.

# ModuleNotFoundError: No module named 'pytest_asyncio'
#   Solution: pip install pytest-asyncio

# Fixture not found
#   Solution: Make sure fixture is in conftest.py or same file

# Async test fails with "RuntimeError: no running event loop"
#   Solution: Use @pytest.mark.asyncio decorator

# ============================================================================
# CONTINUOUS INTEGRATION
# ============================================================================

# GitHub Actions workflow example:
# 
# name: Tests
# on: [push, pull_request]
# jobs:
#   test:
#     runs-on: ubuntu-latest
#     steps:
#       - uses: actions/checkout@v2
#       - uses: actions/setup-python@v2
#       - run: pip install -e .
#       - run: pip install pytest pytest-asyncio pytest-cov
#       - run: pytest --cov=app
#       - run: pytest --junit-xml=test-results.xml

# ============================================================================
# NEXT STEPS
# ============================================================================

# 1. Implement full mock for Supabase client in conftest.py
# 2. Fill in test bodies (currently they are stubs)
# 3. Add more edge case tests
# 4. Add integration tests with real Supabase (optional)
# 5. Set up CI/CD pipeline in GitHub

