"""
Tests for Rate Limiting

Tests rate limit enforcement with:
- Different subscription plans
- Monthly reset
- Request counting
"""

import pytest
import time
from app.services.rate_limiter import (
    RateLimitStore,
    get_rate_limit_for_plan,
    rate_limit_store,
)


# ============================================================================
# TESTS: Rate Limit Store
# ============================================================================

def test_rate_limit_store_initialization():
    """Test RateLimitStore initializes correctly"""
    store = RateLimitStore()
    assert store.data == {}


def test_rate_limit_store_increment():
    """Test incrementing request count"""
    store = RateLimitStore()
    
    count, reset_seconds = store.increment("user123")
    assert count == 1
    assert reset_seconds > 0


def test_rate_limit_store_increment_multiple():
    """Test incrementing count multiple times"""
    store = RateLimitStore()
    
    count1, _ = store.increment("user123")
    count2, _ = store.increment("user123")
    count3, _ = store.increment("user123")
    
    assert count1 == 1
    assert count2 == 2
    assert count3 == 3


def test_rate_limit_store_different_users():
    """Test different users have separate counts"""
    store = RateLimitStore()
    
    count_user1, _ = store.increment("user1")
    count_user2, _ = store.increment("user2")
    count_user1_again, _ = store.increment("user1")
    
    assert count_user1 == 1
    assert count_user2 == 1
    assert count_user1_again == 2


def test_rate_limit_store_get_usage():
    """Test getting usage for user"""
    store = RateLimitStore()
    
    store.increment("user123")
    store.increment("user123")
    
    count, reset_seconds = store.get_usage("user123")
    assert count == 2
    assert reset_seconds > 0


def test_rate_limit_store_get_usage_nonexistent():
    """Test getting usage for user who hasn't made requests"""
    store = RateLimitStore()
    
    count, reset_seconds = store.get_usage("nonexistent")
    assert count == 0
    assert reset_seconds > 0


# ============================================================================
# TESTS: Plan limits
# ============================================================================

def test_get_rate_limit_for_free_plan():
    """Test free plan has 500 requests/month limit"""
    limit = get_rate_limit_for_plan("free")
    assert limit == 500


def test_get_rate_limit_for_pro_plan():
    """Test pro plan has 5000 requests/month limit"""
    limit = get_rate_limit_for_plan("pro")
    assert limit == 5000


def test_get_rate_limit_for_unknown_plan():
    """Test unknown plan defaults to free"""
    limit = get_rate_limit_for_plan("unknown")
    assert limit == 500


# ============================================================================
# TESTS: Monthly reset
# ============================================================================

def test_rate_limit_month_key_format():
    """Test month key is in correct format YYYY-MM"""
    store = RateLimitStore()
    month_key = store.get_month_key()
    
    # Should be YYYY-MM format
    assert len(month_key) == 7
    assert month_key[4] == "-"


def test_rate_limit_reset_time_calculation():
    """Test reset time is calculated for next month"""
    store = RateLimitStore()
    reset_time = store.get_reset_time()
    
    # Reset time should be in the future
    assert reset_time > time.time()


# ============================================================================
# TESTS: Global rate limit store
# ============================================================================

def test_global_rate_limit_store_exists():
    """Test global rate limit store is available"""
    assert rate_limit_store is not None
    assert isinstance(rate_limit_store, RateLimitStore)


def test_global_rate_limit_store_persistence():
    """Test global store persists data across calls"""
    # Reset the store
    rate_limit_store.data.clear()
    
    rate_limit_store.increment("test_user")
    count1, _ = rate_limit_store.get_usage("test_user")
    
    rate_limit_store.increment("test_user")
    count2, _ = rate_limit_store.get_usage("test_user")
    
    assert count1 == 1
    assert count2 == 2

