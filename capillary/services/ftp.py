from __future__ import annotations

from typing import TYPE_CHECKING

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class FTPAPI:
    """API methods for FTP configurations"""

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["NSE_API"]

    def get_ftp_credentials(self, org_id: int, ftp_tag: str) -> APIResponse:
        headers = {
            "X-CAP-API-AUTH-ORG-ID": str(org_id),
            "X-CAP-API-AUTH-USER-ID": "-1",
            "X-CAP-API-AUTH-MODULE": "export",
            "X-CAP-REQUEST-ID": "ftp-export-request",
        }
        return self.client._get(
            f"{self.base_path}/orgs/{org_id}/ftp/{ftp_tag}/",
            headers=headers,
        )
