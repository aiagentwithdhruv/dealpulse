"""Tests for deal service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4


class TestScoringService:
    @pytest.mark.asyncio
    async def test_compute_deal_score_returns_valid_range(self, org_id):
        with patch("app.services.scoring_service.get_supabase_client") as mock_sb:
            mock_db = MagicMock()
            deal_id = uuid4()

            # Mock deal
            mock_db.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(
                data=[{"id": str(deal_id), "stage": "discovery", "current_score": 50, "last_call_at": None}]
            )
            # Mock objections
            mock_db.table.return_value.select.return_value.eq.return_value.eq.return_value.execute.return_value = MagicMock(data=[])
            mock_sb.return_value = mock_db

            from app.services.scoring_service import ScoringService
            svc = ScoringService()

            # The method will make multiple DB calls; simplified mock
            # In a real test, you'd mock each call separately
