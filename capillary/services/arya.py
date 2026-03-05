from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from ..constants import SERVICE_PATHS
from ..exceptions import APIError
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class AryaAPI:
    """API methods for Arya configurations"""

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["ARYA"]

    def get_entities(
        self, entity_type: Literal["STORE", "ZONE", "CONCEPT", "TILL"]
    ) -> APIResponse:
        if not self.client.org_id:
            raise APIError("org_id is required for get_entities")
        return self.client._get(
            f"{self.base_path}/org/{self.client.org_id}/entities",
            params={"type": entity_type},
        )

    def get_org_list(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/org/list")

    def get_customers_count(self) -> APIResponse:
        return self.client._get(f"{SERVICE_PATHS['NSE']}/nfs/filters/customers")
