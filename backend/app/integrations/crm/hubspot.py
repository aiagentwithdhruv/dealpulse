"""
HubSpot CRM provider implementation.

Uses HubSpot CRM API v3 via httpx for deal sync, retrieval, and activity logging.
Supports configurable field mappings per organisation.
"""

from __future__ import annotations

from typing import Any

import httpx
import structlog

from app.integrations.crm.base import (
    CRMActivity,
    CRMDeal,
    CRMProvider,
    CRMProviderType,
    CRMSyncResult,
)

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

HUBSPOT_API_BASE = "https://api.hubapi.com"

# ── Default field mapping (DealPulse → HubSpot) ─────────────────────────────

DEFAULT_FIELD_MAPPING: dict[str, str] = {
    "name": "dealname",
    "stage": "dealstage",
    "amount": "amount",
    "close_date": "closedate",
    "pipeline": "pipeline",
    "deal_score": "hs_deal_score",  # Custom property — must exist in HubSpot
    "next_steps": "description",
}

# HubSpot deal stages to DealPulse stages (configurable per org)
DEFAULT_STAGE_MAPPING: dict[str, str] = {
    "discovery": "appointmentscheduled",
    "qualification": "qualifiedtobuy",
    "demo": "presentationscheduled",
    "proposal": "decisionmakerboughtin",
    "negotiation": "contractsent",
    "closed_won": "closedwon",
    "closed_lost": "closedlost",
}


class HubSpotProvider(CRMProvider):
    """HubSpot CRM adapter using API v3."""

    provider_type = CRMProviderType.HUBSPOT

    def __init__(
        self,
        api_key: str,
        field_mapping: dict[str, str] | None = None,
        stage_mapping: dict[str, str] | None = None,
    ) -> None:
        self._api_key = api_key
        self._field_mapping = field_mapping or DEFAULT_FIELD_MAPPING
        self._stage_mapping = stage_mapping or DEFAULT_STAGE_MAPPING
        self._client = httpx.AsyncClient(
            base_url=HUBSPOT_API_BASE,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(30.0),
        )
        logger.info("hubspot_provider_initialised")

    # ── Connection test ─────────────────────────────────────────────────

    async def test_connection(self) -> bool:
        """Verify HubSpot API access by fetching account info."""
        try:
            resp = await self._client.get("/crm/v3/objects/deals", params={"limit": 1})
            is_ok = resp.status_code == 200
            logger.info("hubspot_connection_test", success=is_ok, status=resp.status_code)
            return is_ok
        except httpx.HTTPError as exc:
            logger.error("hubspot_connection_test_failed", error=str(exc))
            return False

    # ── Deal sync ───────────────────────────────────────────────────────

    async def sync_deal(
        self,
        deal_data: dict[str, Any],
        field_mapping: dict[str, str] | None = None,
        external_id: str | None = None,
    ) -> CRMSyncResult:
        """Create or update a deal in HubSpot.

        Maps DealPulse fields to HubSpot properties using the configured
        field mapping. If external_id is provided, updates the existing
        deal; otherwise creates a new one.
        """
        mapping = field_mapping or self._field_mapping

        # Map DealPulse fields → HubSpot properties
        properties: dict[str, Any] = {}
        synced_fields: list[str] = []

        for dp_field, hs_field in mapping.items():
            if dp_field in deal_data:
                value = deal_data[dp_field]

                # Convert DealPulse stage to HubSpot stage
                if dp_field == "stage" and isinstance(value, str):
                    value = self._stage_mapping.get(value, value)

                properties[hs_field] = value
                synced_fields.append(dp_field)

        payload = {"properties": properties}

        try:
            if external_id:
                # Update existing deal
                resp = await self._client.patch(
                    f"/crm/v3/objects/deals/{external_id}",
                    json=payload,
                )
            else:
                # Create new deal
                resp = await self._client.post(
                    "/crm/v3/objects/deals",
                    json=payload,
                )

            if resp.status_code in (200, 201):
                hs_id = resp.json().get("id", "")
                logger.info(
                    "hubspot_deal_synced",
                    external_id=hs_id,
                    action="update" if external_id else "create",
                    fields_synced=synced_fields,
                )
                return CRMSyncResult.ok(external_id=hs_id, fields_synced=synced_fields)

            error_body = resp.text
            logger.error(
                "hubspot_deal_sync_failed",
                status=resp.status_code,
                body=error_body[:500],
            )
            return CRMSyncResult.fail(
                f"HubSpot API error {resp.status_code}: {error_body[:200]}"
            )

        except httpx.HTTPError as exc:
            logger.exception("hubspot_deal_sync_error")
            return CRMSyncResult.fail(f"HTTP error: {exc}")

    # ── Get deal ────────────────────────────────────────────────────────

    async def get_deal(self, external_id: str) -> CRMDeal | None:
        """Fetch a deal from HubSpot by ID."""
        try:
            resp = await self._client.get(
                f"/crm/v3/objects/deals/{external_id}",
                params={
                    "properties": "dealname,dealstage,amount,closedate,hubspot_owner_id",
                },
            )

            if resp.status_code == 404:
                return None

            if resp.status_code != 200:
                logger.error(
                    "hubspot_get_deal_failed",
                    external_id=external_id,
                    status=resp.status_code,
                )
                return None

            data = resp.json()
            props = data.get("properties", {})

            return CRMDeal(
                external_id=data["id"],
                name=props.get("dealname", ""),
                stage=props.get("dealstage", ""),
                amount=float(props["amount"]) if props.get("amount") else None,
                close_date=props.get("closedate"),
                owner_email=None,  # Requires separate owner lookup
                properties=props,
            )

        except httpx.HTTPError:
            logger.exception("hubspot_get_deal_error", external_id=external_id)
            return None

    # ── List deals ──────────────────────────────────────────────────────

    async def list_deals(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> list[CRMDeal]:
        """List deals from HubSpot with pagination."""
        try:
            params: dict[str, Any] = {
                "limit": min(limit, 100),  # HubSpot max is 100
                "properties": "dealname,dealstage,amount,closedate",
            }

            resp = await self._client.get("/crm/v3/objects/deals", params=params)

            if resp.status_code != 200:
                logger.error("hubspot_list_deals_failed", status=resp.status_code)
                return []

            results = resp.json().get("results", [])
            deals: list[CRMDeal] = []

            for item in results:
                props = item.get("properties", {})
                deals.append(
                    CRMDeal(
                        external_id=item["id"],
                        name=props.get("dealname", ""),
                        stage=props.get("dealstage", ""),
                        amount=float(props["amount"]) if props.get("amount") else None,
                        close_date=props.get("closedate"),
                        properties=props,
                    )
                )

            logger.info("hubspot_deals_listed", count=len(deals))
            return deals

        except httpx.HTTPError:
            logger.exception("hubspot_list_deals_error")
            return []

    # ── Create activity (call note) ─────────────────────────────────────

    async def create_activity(
        self,
        activity: CRMActivity,
    ) -> CRMSyncResult:
        """Log a call engagement in HubSpot.

        Creates an engagement of type CALL with the call summary and
        associates it with the deal if an associated_deal_id is provided.
        """
        # HubSpot Engagements API v1 for call logging
        engagement_payload: dict[str, Any] = {
            "engagement": {
                "type": "CALL",
                "active": True,
            },
            "metadata": {
                "body": activity.body,
                "subject": activity.subject,
                "status": "COMPLETED",
                "durationMilliseconds": (activity.duration_minutes or 0) * 60_000,
            },
            "associations": {},
        }

        # Associate with deal if ID provided
        if activity.associated_deal_id:
            engagement_payload["associations"]["dealIds"] = [
                int(activity.associated_deal_id)
            ]

        try:
            resp = await self._client.post(
                "/engagements/v1/engagements",
                json=engagement_payload,
            )

            if resp.status_code in (200, 201):
                engagement_id = str(resp.json().get("engagement", {}).get("id", ""))
                logger.info(
                    "hubspot_activity_created",
                    engagement_id=engagement_id,
                    activity_type=activity.activity_type,
                    deal_id=activity.associated_deal_id,
                )
                return CRMSyncResult.ok(
                    external_id=engagement_id,
                    fields_synced=["subject", "body", "duration", "status"],
                )

            error_body = resp.text
            logger.error(
                "hubspot_activity_create_failed",
                status=resp.status_code,
                body=error_body[:500],
            )
            return CRMSyncResult.fail(
                f"HubSpot engagement API error {resp.status_code}: {error_body[:200]}"
            )

        except httpx.HTTPError as exc:
            logger.exception("hubspot_activity_create_error")
            return CRMSyncResult.fail(f"HTTP error: {exc}")

    # ── Lifecycle ───────────────────────────────────────────────────────

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()
        logger.info("hubspot_provider_closed")
