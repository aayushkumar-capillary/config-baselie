"""Audience API (IRIS)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Optional

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class AudienceAPI:
    """API methods for Audience (IRIS). response.data is a list of audience dicts."""

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["IRIS"]

    def _org_header(self) -> Optional[Dict[str, str]]:
        if self.client.org_id:
            return {"X-CAP-API-AUTH-ORG-ID": str(self.client.org_id)}
        return None

    def get_audiences(
        self, search: str, limit: int = 10, offset: int = 0
    ) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/audience",
            params={"limit": limit, "offset": offset, "search": search},
            headers=self._org_header(),
        )

    def get_audience_by_id(self, aid: str) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/audience/{aid}",
            headers=self._org_header(),
        )
