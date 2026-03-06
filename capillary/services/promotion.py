from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class PromotionAPI:
    """API methods for Promotion configurations

    Response pattern: ``{"status": {"code": 200}, "data": [...]}``
    or ``{"success": true, "status": 200, "result": ...}``
    Access unwrapped data via ``response.data``.
    """

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["PROMOTION_MANAGEMENT"]

    def _org_header(self) -> Optional[Dict[str, str]]:
        if self.client.org_id:
            return {"X-CAP-API-AUTH-ORG-ID": str(self.client.org_id)}
        return None

    def get_cart_promo_or_gift_voucher_by_id(
        self, promotion_id: str
    ) -> APIResponse:
        """Get a cart promotion or gift voucher by ID.

        ``response.data`` → list of promotion dicts, each containing:
        ``id``, ``name``, ``orgId``, ``priority``, ``active``, ``type``,
        ``storeCriteria``, ``messageLabel``, etc.
        """
        return self.client._get(f"{self.base_path}/promotions/{promotion_id}")

    def get_cart_promo_or_gift_voucher_by_name(
        self,
        name: Optional[str] = None,
        promotion_types: Optional[str] = None,
        promotion_mode: Optional[str] = None,
        active: Optional[bool] = None,
        campaign_id: Optional[int] = None,
        unclaimed_only: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        sort_on: Optional[str] = None,
        order: Optional[str] = None,
    ) -> APIResponse:
        """List cart promotions / gift vouchers with filters, pagination, and optional sort.

        Pagination: use limit and offset. Sort: pass sort_on (e.g. "LAST_UPDATED_ON", "ID")
        and order ("ASC" or "DESC"). Response data via response.data.
        """
        params: Dict[str, Any] = {}
        if name:
            params["name"] = name
        if promotion_types:
            params["promotionTypes"] = promotion_types
        if promotion_mode:
            params["promotionMode"] = promotion_mode
        if active is not None:
            params["active"] = "true" if active else "false"
        if campaign_id is not None:
            params["campaignId"] = campaign_id
        if unclaimed_only is not None:
            params["unclaimedOnly"] = "true" if unclaimed_only else "false"
        if limit is not None:
            params["limit"] = limit
        if offset is not None:
            params["offset"] = offset
        if sort_on is not None:
            params["sortOn"] = sort_on
        if order is not None:
            params["order"] = order
        return self.client._get(
            f"{self.base_path}/promotions/filters", params=params or None
        )

    def get_vendors_list(self, brand_id: int) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['INCENTIVES']}/rewards/vendors/list/brand/{brand_id}"
        )

    def get_vendor_redemptions_list(
        self,
        redemption_type: Optional[str] = None,
        brand_id: Optional[int] = None,
        vendor_id: Optional[int] = None,
        vendor_redemption_id: Optional[int] = None,
    ) -> APIResponse:
        base_url = f"{SERVICE_PATHS['INCENTIVES']}/rewards/vendors"
        if vendor_redemption_id is None and brand_id is None and redemption_type is not None:
            url = f"{base_url}/vendor/redemption/list"
            params: Optional[Dict[str, Any]] = {"redemptionType": redemption_type}
            if vendor_id is not None:
                params["vendorId"] = vendor_id
        else:
            url = f"{base_url}/vendor/{vendor_id}/redemption/{vendor_redemption_id}/brand/{brand_id}"
            params = None
        return self.client._get(url, params=params)

    def get_segments_list(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['NSE']}/nse/segmentation-api/v2/segments",
            params={"isActive": "true"},
            headers=self._org_header(),
        )

    def get_categories_list(self, brand_id: int) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['INCENTIVES']}/rewards/settings/category/brand/{brand_id}"
        )

    def get_languages_list(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['INCENTIVES']}/rewards/settings/languages",
            params={"status": "ENABLED"},
        )

    def get_groups_list(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['INCENTIVES']}/rewards/settings/groups",
            params={
                "orderBy": "DESC",
                "sortOn": "LAST_UPDATED_ON",
                "size": 10000,
            },
        )

    def get_custom_fields_list(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['INCENTIVES']}/rewards/settings/custom-fields/unified-cf-rc",
            params={"transformForLinking": "true", "scope": "REWARD"},
        )

    def get_reward_response_by_id(
        self, reward_id: int, brand_id: int
    ) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['INCENTIVES']}/rewards/reward/{reward_id}/brand/{brand_id}"
        )

    def get_rewards_list(self, brand_id: int, reward_name: str) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['INCENTIVES']}/rewards/list/brand/{brand_id}",
            params={"rewardName": reward_name, "sortOn": "LAST_UPDATED_ON"},
        )
