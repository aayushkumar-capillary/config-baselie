from __future__ import annotations

from typing import TYPE_CHECKING

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class IntouchAPI:
    """API methods for Intouch configurations"""

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["INTOUCH_API"]

    def get_organization_hierarchy(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/organization/hierarchy")
