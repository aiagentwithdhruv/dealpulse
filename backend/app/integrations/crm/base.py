"""
CRM provider abstract base class.

All CRM integrations (HubSpot, Salesforce, Zoho) implement this interface.
The CRM service layer interacts only with this ABC — never with
vendor-specific code directly.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class CRMProviderType(str, Enum):
    """Supported CRM platforms."""

    HUBSPOT = "hubspot"
    SALESFORCE = "salesforce"
    ZOHO = "zoho"


@dataclass(slots=True)
class CRMSyncResult:
    """Outcome of a CRM sync operation."""

    success: bool
    external_id: str | None = None
    fields_synced: list[str] = field(default_factory=list)
    error: str | None = None

    @classmethod
    def ok(
        cls,
        external_id: str,
        fields_synced: list[str] | None = None,
    ) -> CRMSyncResult:
        return cls(
            success=True,
            external_id=external_id,
            fields_synced=fields_synced or [],
        )

    @classmethod
    def fail(cls, error: str) -> CRMSyncResult:
        return cls(success=False, error=error)


@dataclass(frozen=True, slots=True)
class CRMDeal:
    """Normalised deal representation returned from any CRM provider."""

    external_id: str
    name: str
    stage: str
    amount: float | None = None
    close_date: str | None = None
    owner_email: str | None = None
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class CRMActivity:
    """An activity (call note, task) to push to the CRM."""

    subject: str
    body: str
    activity_type: str = "call"  # call, email, task, meeting
    associated_deal_id: str | None = None
    duration_minutes: int | None = None
    properties: dict[str, Any] = field(default_factory=dict)


class CRMProvider(ABC):
    """Abstract CRM adapter — each vendor implementation extends this."""

    provider_type: CRMProviderType

    @abstractmethod
    async def test_connection(self) -> bool:
        """Verify that credentials are valid and the CRM is reachable.

        Returns:
            True if the connection is healthy, False otherwise.
        """
        ...

    @abstractmethod
    async def sync_deal(
        self,
        deal_data: dict[str, Any],
        field_mapping: dict[str, str] | None = None,
        external_id: str | None = None,
    ) -> CRMSyncResult:
        """Create or update a deal in the CRM.

        Args:
            deal_data: DealPulse deal fields to sync.
            field_mapping: Optional mapping of DealPulse field names to CRM field names.
            external_id: Existing CRM deal ID for updates (None = create).

        Returns:
            CRMSyncResult with the external ID and synced fields.
        """
        ...

    @abstractmethod
    async def get_deal(self, external_id: str) -> CRMDeal | None:
        """Fetch a deal from the CRM by its external ID.

        Args:
            external_id: The CRM-native deal identifier.

        Returns:
            Normalised CRMDeal or None if not found.
        """
        ...

    @abstractmethod
    async def list_deals(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> list[CRMDeal]:
        """List deals from the CRM with pagination.

        Args:
            limit: Maximum number of deals to return.
            offset: Number of deals to skip.
            filters: Optional vendor-specific filters.

        Returns:
            List of normalised CRMDeal objects.
        """
        ...

    @abstractmethod
    async def create_activity(
        self,
        activity: CRMActivity,
    ) -> CRMSyncResult:
        """Log a call note or activity in the CRM.

        Args:
            activity: The activity to create.

        Returns:
            CRMSyncResult with the created activity's external ID.
        """
        ...
