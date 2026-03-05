from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Literal, Optional

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class CouponAPI:
    """API methods for Coupon configurations

    Response pattern: ``{"success": true, "status": 200, "result": ...}``
    Access unwrapped data via ``response.data``.
    """

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["COUPONS_API"]

    def list_coupon_series(
        self,
        program_id: Optional[int] = None,
        owned_by: Optional[Literal["LOYALTY"]] = None,
        include_unclaimed: Optional[bool] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> APIResponse:
        """List coupon series configs.

        ``response.data`` → list of coupon series dicts, each containing:
        ``id``, ``seriesName``, ``seriesCode``, ``created_by``,
        ``valid_till_date``, ``dvs_expiry_date``, etc.
        """
        params: Dict[str, Any] = {"ownedBy": owned_by or "NONE"}
        if program_id is not None:
            params["ownerId"] = program_id
        if include_unclaimed is True:
            params["includeUnclaimed"] = "true"
        if limit is not None:
            params["limit"] = limit
        if offset is not None:
            params["offset"] = offset
        return self.client._get(f"{self.base_path}/config", params=params)

    def get_coupon_series_by_id(self, series_id: int) -> APIResponse:
        """Get a single coupon series by ID.

        ``response.data`` → coupon series dict.
        """
        return self.client._get(f"{self.base_path}/config/{series_id}")

    def get_custom_property(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/customProperty")

    def get_org_settings(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/orgSettings")

    def get_product_categories(
        self,
        parent_id: Optional[int] = None,
        include_children: bool = False,
    ) -> APIResponse:
        params: Dict[str, Any] = {}
        if parent_id is not None:
            params["parent_id"] = parent_id
        if include_children:
            params["include_children"] = "true"
        return self.client._get(
            f"{self.base_path}/entity/product/categories",
            params=params or None,
        )

    def get_product_brands(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/entity/product/brands")

    def get_product_attributes(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/entity/product/attributes")
