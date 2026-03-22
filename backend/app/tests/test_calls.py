"""Tests for call service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4


class TestCallService:
    @pytest.mark.asyncio
    async def test_create_call_returns_ws_url(self, org_id, user_id):
        with patch("app.services.call_service.get_supabase_client") as mock_sb, \
             patch("app.services.call_service.get_redis") as mock_redis:
            mock_db = MagicMock()
            call_id = str(uuid4())
            mock_db.table.return_value.insert.return_value.execute.return_value = MagicMock(
                data=[{"id": call_id, "status": "created", "organization_id": str(org_id)}]
            )
            mock_db.table.return_value.select.return_value.eq.return_value.execute.return_value = MagicMock(data=[])
            mock_sb.return_value = mock_db
            mock_redis.return_value = AsyncMock()

            from app.services.call_service import CallService
            svc = CallService()

            class FakePayload:
                def model_dump(self, **kwargs):
                    return {"deal_id": str(uuid4()), "call_type": "outbound"}

            result = await svc.create_call(org_id, user_id, FakePayload())
            assert "ws_url" in result
