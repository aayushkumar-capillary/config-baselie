from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class RewardAPI:
    """API methods for Reward configurations

    Response pattern varies:
      * ``get_custom_fields`` returns a bare list ``[{...}]``
      * Others use ``{"success": ..., "result": ...}`` or POST bodies

    Access unwrapped data via ``response.data``.
    """

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["REWARD_CORE"]

    def _org_header(self) -> Optional[Dict[str, str]]:
        if self.client.org_id:
            return {"X-CAP-API-AUTH-ORG-ID": str(self.client.org_id)}
        return None

    def list_catalog_rewards(self, brand_id: int) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/reward/brand/{brand_id}",
            headers=self._org_header(),
        )

    def get_brands(self, org_ids: Optional[List[int]] = None) -> APIResponse:
        org_id_list = org_ids if org_ids else (
            [self.client.org_id] if self.client.org_id else []
        )
        return self.client._post(
            f"{self.base_path}/brand/getAll",
            json={"orgIds": org_id_list},
            headers=self._org_header(),
        )

    def get_fulfillment_status(self) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/fulfillmentStatus",
            headers=self._org_header(),
        )

    def get_custom_fields(self) -> APIResponse:
        """Get reward custom fields.

        ``response.data`` → list of custom field dicts (bare list response),
        each containing: ``id``, ``orgId``, ``name``, ``description``,
        ``isMandatory``, ``isActive``, ``dataType``, ``scope``, etc.
        """
        return self.client._get(
            f"{self.base_path}/brand/customfield",
            headers=self._org_header(),
        )
