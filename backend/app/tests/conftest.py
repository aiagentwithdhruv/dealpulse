"""Shared test fixtures for DealPulse backend tests."""

import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

# Set test env before any imports
os.environ.update({
    "APP_ENV": "development",
    "SUPABASE_URL": "https://test.supabase.co",
    "SUPABASE_ANON_KEY": "test-anon-key",
    "SUPABASE_SERVICE_ROLE_KEY": "test-service-key",
    "DATABASE_URL": "postgresql://test:test@localhost:5432/test",
    "DEEPGRAM_API_KEY": "test-deepgram-key",
    "OPENAI_API_KEY": "test-openai-key",
    "REDIS_URL": "redis://localhost:6379/0",
    "JWT_SECRET": "test-jwt-secret-must-be-at-least-32-chars-long",
})


@pytest.fixture
def org_id():
    return uuid4()


@pytest.fixture
def user_id():
    return uuid4()


@pytest.fixture
def mock_supabase():
    """Mock Supabase client."""
    mock = MagicMock()
    mock.table.return_value.select.return_value.eq.return_value.execute.return_value = MagicMock(data=[], count=0)
    mock.table.return_value.insert.return_value.execute.return_value = MagicMock(data=[{"id": str(uuid4())}])
    mock.table.return_value.update.return_value.eq.return_value.execute.return_value = MagicMock(data=[{}])
    return mock


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    mock = AsyncMock()
    mock.get.return_value = None
    mock.get_json.return_value = None
    mock.ping.return_value = True
    return mock
