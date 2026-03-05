from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class CartPromotionAPI:
    """API methods for Cart Promotion configurations

    Response pattern: ``{"data": [...]}``
    Access unwrapped data via ``response.data``.
    """

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["PROMOTION_MANAGEMENT"]

    def get_custom_fields_for_cart_promotion(self) -> APIResponse:
        """Get custom fields available for cart promotions.

        ``response.data`` → list of field dicts, each containing:
        ``fieldName``, ``dataType``, ``isRequired``.
        """
        return self.client._get(
            f"{self.base_path}/promotions/settings/custom_field"
        )

    def get_cart_promotion_features_by_id(
        self, cart_promotion_id: str, feature_type: str
    ) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/promotions/{cart_promotion_id}/{feature_type}",
            headers={"Content-Type": "application/json"},
        )
