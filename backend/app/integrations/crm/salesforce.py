"""
Salesforce CRM provider implementation.

Uses Salesforce REST API via httpx with OAuth 2.0 token management.
Supports configurable field mappings per organisation.
"""

from __future__ import annotations

import time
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

# ── Default field mapping (DealPulse → Salesforce) ───────────────────────────

DEFAULT_FIELD_MAPPING: dict[str, str] = {
    "name": "Name",
    "stage": "StageName",
    "amount": "Amount",
    "close_date": "CloseDate",
    "deal_score": "DealPulse_Score__c",  # Custom field — must exist in SF
    "next_steps": "NextStep",
    "description": "Description",
}

DEFAULT_STAGE_MAPPING: dict[str, str] = {
    "discovery": "Prospecting",
    "qualification": "Qualification",
    "demo": "Needs Analysis",
    "proposal": "Proposal/Price Quote",
    "negotiation": "Negotiation/Review",
    "closed_won": "Closed Won",
    "closed_lost": "Closed Lost",
}

# ── Token expiry buffer (refresh 5 min before expiry) ────────────────────────
_TOKEN_REFRESH_BUFFER_S = 300


class SalesforceProvider(CRMProvider):
    """Salesforce CRM adapter using REST API v58.0."""

    provider_type = CRMProviderType.SALESFORCE

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        refresh_token: str,
        instance_url: str,
        api_version: str = "v58.0",
        field_mapping: dict[str, str] | None = None,
        stage_mapping: dict[str, str] | None = None,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._refresh_token = refresh_token
        self._instance_url = instance_url.rstrip("/")
        self._api_version = api_version
        self._field_mapping = field_mapping or DEFAULT_FIELD_MAPPING
        self._stage_mapping = stage_mapping or DEFAULT_STAGE_MAPPING

        # OAuth token state
        self._access_token: str | None = None
        self._token_expires_at: float = 0.0

        self._client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))
        logger.info(
            "salesforce_provider_initialised",
            instance_url=self._instance_url,
            api_version=api_version,
        )

    # ── OAuth token management ──────────────────────────────────────────

    async def _ensure_token(self) -> str:
        """Ensure we have a valid access token, refreshing if needed."""
        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token

        logger.info("salesforce_refreshing_token")

        resp = await self._client.post(
            "https://login.salesforce.com/services/oauth2/token",
            data={
                "grant_type": "refresh_token",
                "client_id": self._client_id,
                "client_secret": self._client_secret,
                "refresh_token": self._refresh_token,
            },
        )

        if resp.status_code != 200:
            error = resp.text
            logger.error(
                "salesforce_token_refresh_failed",
                status=resp.status_code,
                body=error[:300],
            )
            raise RuntimeError(f"Salesforce token refresh failed: {error[:200]}")

        token_data = resp.json()
        self._access_token = token_data["access_token"]

        # Salesforce doesn't always return expires_in — default to 2 hours
        expires_in = int(token_data.get("expires_in", 7200))
        self._token_expires_at = time.time() + expires_in - _TOKEN_REFRESH_BUFFER_S

        # Update instance URL if returned (can change after token refresh)
        if "instance_url" in token_data:
            self._instance_url = token_data["instance_url"].rstrip("/")

        logger.info("salesforce_token_refreshed", expires_in=expires_in)
        return self._access_token

    async def _request(
        self,
        method: str,
        path: str,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Make an authenticated request to the Salesforce REST API."""
        token = await self._ensure_token()
        url = f"{self._instance_url}/services/data/{self._api_version}{path}"

        resp = await self._client.request(
            method=method,
            url=url,
            json=json,
            params=params,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )

        # Handle expired token (401) — retry once with refreshed token
        if resp.status_code == 401:
            self._access_token = None
            token = await self._ensure_token()
            resp = await self._client.request(
                method=method,
                url=url,
                json=json,
                params=params,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
            )

        return resp

    # ── Connection test ─────────────────────────────────────────────────

    async def test_connection(self) -> bool:
        """Verify Salesforce API access by querying limits."""
        try:
            resp = await self._request("GET", "/limits/")
            is_ok = resp.status_code == 200
            logger.info(
                "salesforce_connection_test",
                success=is_ok,
                status=resp.status_code,
            )
            return is_ok
        except Exception as exc:
            logger.error("salesforce_connection_test_failed", error=str(exc))
            return False

    # ── Deal sync ───────────────────────────────────────────────────────

    async def sync_deal(
        self,
        deal_data: dict[str, Any],
        field_mapping: dict[str, str] | None = None,
        external_id: str | None = None,
    ) -> CRMSyncResult:
        """Create or update an Opportunity in Salesforce."""
        mapping = field_mapping or self._field_mapping

        # Map DealPulse fields → Salesforce Opportunity fields
        sf_fields: dict[str, Any] = {}
        synced_fields: list[str] = []

        for dp_field, sf_field in mapping.items():
            if dp_field in deal_data:
                value = deal_data[dp_field]

                # Convert DealPulse stage to Salesforce stage
                if dp_field == "stage" and isinstance(value, str):
                    value = self._stage_mapping.get(value, value)

                sf_fields[sf_field] = value
                synced_fields.append(dp_field)

        try:
            if external_id:
                # Update existing Opportunity
                resp = await self._request(
                    "PATCH",
                    f"/sobjects/Opportunity/{external_id}",
                    json=sf_fields,
                )
                # Salesforce PATCH returns 204 on success
                if resp.status_code == 204:
                    logger.info(
                        "salesforce_deal_updated",
                        external_id=external_id,
                        fields_synced=synced_fields,
                    )
                    return CRMSyncResult.ok(
                        external_id=external_id,
                        fields_synced=synced_fields,
                    )
            else:
                # Create new Opportunity
                resp = await self._request(
                    "POST",
                    "/sobjects/Opportunity/",
                    json=sf_fields,
                )
                if resp.status_code == 201:
                    sf_id = resp.json().get("id", "")
                    logger.info(
                        "salesforce_deal_created",
                        external_id=sf_id,
                        fields_synced=synced_fields,
                    )
                    return CRMSyncResult.ok(
                        external_id=sf_id,
                        fields_synced=synced_fields,
                    )

            error_body = resp.text
            logger.error(
                "salesforce_deal_sync_failed",
                status=resp.status_code,
                body=error_body[:500],
            )
            return CRMSyncResult.fail(
                f"Salesforce API error {resp.status_code}: {error_body[:200]}"
            )

        except httpx.HTTPError as exc:
            logger.exception("salesforce_deal_sync_error")
            return CRMSyncResult.fail(f"HTTP error: {exc}")

    # ── Get deal ────────────────────────────────────────────────────────

    async def get_deal(self, external_id: str) -> CRMDeal | None:
        """Fetch an Opportunity from Salesforce by ID."""
        try:
            resp = await self._request(
                "GET",
                f"/sobjects/Opportunity/{external_id}",
            )

            if resp.status_code == 404:
                return None

            if resp.status_code != 200:
                logger.error(
                    "salesforce_get_deal_failed",
                    external_id=external_id,
                    status=resp.status_code,
                )
                return None

            data = resp.json()

            return CRMDeal(
                external_id=data.get("Id", external_id),
                name=data.get("Name", ""),
                stage=data.get("StageName", ""),
                amount=data.get("Amount"),
                close_date=data.get("CloseDate"),
                owner_email=None,  # Requires separate owner query
                properties=data,
            )

        except httpx.HTTPError:
            logger.exception("salesforce_get_deal_error", external_id=external_id)
            return None

    # ── List deals ──────────────────────────────────────────────────────

    async def list_deals(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> list[CRMDeal]:
        """List Opportunities from Salesforce using SOQL."""
        soql = (
            "SELECT Id, Name, StageName, Amount, CloseDate, NextStep "
            f"FROM Opportunity ORDER BY CreatedDate DESC LIMIT {limit} OFFSET {offset}"
        )

        try:
            resp = await self._request(
                "GET",
                "/query/",
                params={"q": soql},
            )

            if resp.status_code != 200:
                logger.error("salesforce_list_deals_failed", status=resp.status_code)
                return []

            records = resp.json().get("records", [])
            deals: list[CRMDeal] = []

            for record in records:
                deals.append(
                    CRMDeal(
                        external_id=record["Id"],
                        name=record.get("Name", ""),
                        stage=record.get("StageName", ""),
                        amount=record.get("Amount"),
                        close_date=record.get("CloseDate"),
                        properties=record,
                    )
                )

            logger.info("salesforce_deals_listed", count=len(deals))
            return deals

        except httpx.HTTPError:
            logger.exception("salesforce_list_deals_error")
            return []

    # ── Create activity (Task) ──────────────────────────────────────────

    async def create_activity(
        self,
        activity: CRMActivity,
    ) -> CRMSyncResult:
        """Create a Task object in Salesforce to log a call.

        Associates the Task with the Opportunity via WhatId.
        """
        task_data: dict[str, Any] = {
            "Subject": activity.subject,
            "Description": activity.body,
            "Status": "Completed",
            "Priority": "Normal",
            "TaskSubtype": "Call",
            "Type": "Call",
        }

        if activity.associated_deal_id:
            task_data["WhatId"] = activity.associated_deal_id

        if activity.duration_minutes:
            task_data["CallDurationInSeconds"] = activity.duration_minutes * 60

        try:
            resp = await self._request(
                "POST",
                "/sobjects/Task/",
                json=task_data,
            )

            if resp.status_code == 201:
                task_id = resp.json().get("id", "")
                logger.info(
                    "salesforce_activity_created",
                    task_id=task_id,
                    deal_id=activity.associated_deal_id,
                )
                return CRMSyncResult.ok(
                    external_id=task_id,
                    fields_synced=["subject", "description", "status", "type"],
                )

            error_body = resp.text
            logger.error(
                "salesforce_activity_create_failed",
                status=resp.status_code,
                body=error_body[:500],
            )
            return CRMSyncResult.fail(
                f"Salesforce Task API error {resp.status_code}: {error_body[:200]}"
            )

        except httpx.HTTPError as exc:
            logger.exception("salesforce_activity_create_error")
            return CRMSyncResult.fail(f"HTTP error: {exc}")

    # ── Lifecycle ───────────────────────────────────────────────────────

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()
        logger.info("salesforce_provider_closed")
