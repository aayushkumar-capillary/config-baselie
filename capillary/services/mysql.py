from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Literal, Optional

from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class MySQLAPI:
    """API methods for MySQL event queries"""

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = "/ask-aira/copilot/mysql"

    def get_events(
        self,
        event_type: Literal["promotions", "voucher_series", "target_groups"],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        sort: Optional[str] = None,
        shard: Optional[str] = None,
    ) -> APIResponse:
        params: Dict[str, Any] = {}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        if limit:
            params["limit"] = limit
        if sort:
            params["sort"] = sort
        if shard:
            params["shard"] = shard
        headers = (
            {"X-CAP-API-AUTH-ORG-ID": str(self.client.org_id)}
            if self.client.org_id
            else None
        )
        return self.client._get(
            f"{self.base_path}/events/{event_type}",
            params=params or None,
            headers=headers,
        )
