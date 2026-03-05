from typing import Optional

from .base_client import BaseAPIClient
from .config import Config
from .services import (
    AryaAPI,
    AudienceAPI,
    CampaignAPI,
    CartPromotionAPI,
    CouponAPI,
    FTPAPI,
    IntouchAPI,
    LoyaltyAPI,
    MySQLAPI,
    OrgSettingsAPI,
    PromotionAPI,
    RAGAPI,
    RewardAPI,
)


class CapillaryAPIClient(BaseAPIClient):
    """Main Capillary API Client - Aggregates all service APIs"""

    def __init__(
        self,
        host: str,
        token: Optional[str] = None,
        org_id: Optional[int] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ):
        super().__init__(host, token, org_id)
        self.username = username or Config.API_USERNAME
        self.password = password or Config.API_PASSWORD

        self.coupon = CouponAPI(self)
        self.loyalty = LoyaltyAPI(self)
        self.campaigns = CampaignAPI(self)
        self.promotion = PromotionAPI(self)
        self.reward = RewardAPI(self)
        self.org_settings = OrgSettingsAPI(self)
        self.cart_promotion = CartPromotionAPI(self)
        self.intouch = IntouchAPI(self)
        self.arya = AryaAPI(self)
        self.ftp = FTPAPI(self)
        self.audience = AudienceAPI(self)
        self.rag = RAGAPI(self)
        self.mysql = MySQLAPI(self)
