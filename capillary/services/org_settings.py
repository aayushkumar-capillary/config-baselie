from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class OrgSettingsAPI:
    """API methods for Organization Settings

    Response patterns:
      * Target groups/events: ``{"success": true, "status": {...}, "response": {...}}``
        → ``response.data`` is the ``response`` dict (contains ``targets`` or ``events``)
      * Customer labels: ``{"success": true, "status": 200, "result": {"data": [...]}}``
        → ``response.data`` is the ``result`` dict
    """

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["ORG_SETTINGS"]

    def get_till_details(self, till_code: str) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/target-groups/till-credentials",
            params={"code": till_code},
        )

    def get_all_target_groups(
        self,
        name: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> APIResponse:
        """Get all target groups.

        ``response.data`` → dict with ``targets`` list, each containing:
        ``id``, ``attribution`` (createdOn, lastUpdatedOn, etc.),
        and target configuration details.
        """
        params: Dict[str, Any] = {
            "limit": limit if limit is not None else 10000,
            "offset": offset if offset is not None else 0,
            "type": "DEFAULT~UNIFIED~STREAKS~NON_CONTINUOUS_STREAKS",
        }
        if name:
            params["name"] = name
        return self.client._get(
            f"{self.base_path}/target-groups/targets", params=params
        )

    def get_tg_by_id(self, tg_id: int) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/target-groups/targetGroup/{tg_id}",
            params={"includePeriods": "true"},
        )

    def get_periods_for_target_group(self, target_group_id: int) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/target-groups/targetGroups/targetPeriods/{target_group_id}"
        )

    def get_behavioral_events(self) -> APIResponse:
        """Get all behavioral events.

        ``response.data`` → dict with ``events`` list, each containing:
        ``clickEventsMeta`` (``eventId``, ``eventName``, ``eventType``,
        ``actions``, ``fields`` list), etc.
        """
        return self.client._get(f"{self.base_path}/events/list")

    def get_customer_labels(self) -> APIResponse:
        """Get customer status labels.

        ``response.data`` → dict with ``data`` list, each containing:
        ``id``, ``label``, ``isActive``, ``status``, ``type``,
        ``orgId``, ``createdOn``, ``default``, etc.
        """
        return self.client._get(
            f"{self.base_path}/customer-status-configuration/labels"
        )
