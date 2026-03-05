from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class CampaignAPI:
    """API methods for Campaign (IRIS) configurations

    Response patterns vary by endpoint:
      * Audiences:  ``{"data": [...]}``  →  ``response.data`` is a list
      * Campaigns:  ``{"entity": {...}, "warnings": [...]}``  →  ``response.data`` is the entity dict
    """

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["IRIS"]

    def _org_header(self) -> Optional[Dict[str, str]]:
        if self.client.org_id:
            return {"X-CAP-API-AUTH-ORG-ID": str(self.client.org_id)}
        return None

    # ── Audiences ──────────────────────────────────────────────────────

    def get_audiences(
        self, search: str, limit: int = 10, offset: int = 0
    ) -> APIResponse:
        """Search audiences.

        ``response.data`` → list of audience dicts, each containing:
        ``id``, ``label``, ``status``, ``type``, ``reloadType``,
        ``auditInfo``, ``versionId``, ``reachabilityStatus``, etc.
        """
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

    # ── Campaigns ─────────────────────────────────────────────────────

    def list_campaigns(
        self, campaign_name: str = "", limit: int = 10, offset: int = 0
    ) -> APIResponse:
        """List campaigns matching a search term.

        ``response.data`` → dict with ``campaignsResponses`` list, each containing:
        ``campaignId``, ``name``, ``description``, ``type``,
        ``startDate``, ``endDate``, ``testControl``, etc.
        """
        return self.client._post(
            f"{self.base_path}/campaigns/filter",
            json={"limit": limit, "offset": offset, "search": campaign_name},
            headers=self._org_header(),
        )

    def get_campaign_by_id(self, campaign_id: int) -> APIResponse:
        """Get a single campaign.

        ``response.data`` → campaign dict with fields:
        ``campaignId``, ``name``, ``type``, ``startDate``, ``endDate``,
        ``testControl``, ``orgUnitId``, ``attributionId``, etc.
        """
        return self.client._get(
            f"{self.base_path}/campaigns/{campaign_id}",
            headers=self._org_header(),
        )

    def check_campaign_name_already_exists(
        self, campaign_name: str
    ) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/campaigns/checkExists",
            params={"name": campaign_name},
            headers=self._org_header(),
        )

    def get_default_attribution(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['ADIONA']}/attribution/default",
            headers=self._org_header(),
        )

    def get_referral_and_survey(self) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/campaigns/type",
            params={"type": ["SURVEY", "REFERRAL"]},
            headers=self._org_header(),
        )

    # ── Messages ──────────────────────────────────────────────────────

    def list_campaign_messages(
        self, campaign_id: int, limit: int = 10, offset: int = 0
    ) -> APIResponse:
        return self.client._post(
            f"{self.base_path}/campaigns/{campaign_id}/messages/filter",
            json={"limit": limit, "offset": offset},
            headers=self._org_header(),
        )

    def get_campaign_message_by_id(
        self, campaign_id: int, message_id: str
    ) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/campaigns/{campaign_id}/messages/{message_id}",
            headers=self._org_header(),
        )

    def check_message_name_already_exists(
        self, campaign_id: int, message_name: str
    ) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/campaigns/{campaign_id}/messages/checkExists",
            params={"name": message_name},
            headers=self._org_header(),
        )

    # ── Templates ─────────────────────────────────────────────────────

    def get_sms_templates(self, trai_enabled: bool = False) -> APIResponse:
        params: Dict[str, Any] = {}
        if trai_enabled:
            params["traiEnable"] = "true"
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/templates/v1/Sms",
            params=params or None,
            headers=self._org_header(),
        )

    def get_sms_template_by_id(self, template_id: str) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/templates/v1/{template_id}/SMS",
            headers=self._org_header(),
        )

    def get_email_templates(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/templates/v1/Email",
            headers=self._org_header(),
        )

    def get_email_template_by_id(self, template_id: str) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/templates/v1/{template_id}/EMAIL",
            headers=self._org_header(),
        )

    def get_email_template_content(self, template_url: str) -> str:
        """Fetch raw email template HTML content from a URL."""
        resp = self.client._get(template_url, headers=self._org_header())
        return resp.get("text", "")

    def get_push_notification_template_by_id(
        self, template_id: str
    ) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/templates/v1/{template_id}/SMS",
            headers=self._org_header(),
        )

    # ── Channels / Accounts ───────────────────────────────────────────

    def get_domain_properties(self, channel: str) -> APIResponse:
        """Get domain properties for a communication channel.

        ``response.data`` → dict keyed by channel (e.g. ``"SMS"``),
        each value a list of domain property dicts with ``domainName``,
        ``contactInfo``, etc.
        """
        return self.client._get(
            f"{self.base_path}/org/campaign/meta/domainProperties",
            params={"channel": channel},
            headers=self._org_header(),
        )

    def get_brand_point_of_contact(self) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/audience",
            params={"types": "ORG_USERS"},
            headers=self._org_header(),
        )

    def get_program_configurations(self) -> APIResponse:
        """Get loyalty program configs for campaign targeting.

        ``response.data`` → list of program config dicts, each containing:
        ``programId``, ``name``, ``pointsCurrencyRatio``, ``default``,
        ``active``, ``tiers`` (list), ``strategy`` (dict), etc.
        """
        return self.client._get(
            f"{self.base_path}/org/campaign/meta/loyaltyProgram",
            headers=self._org_header(),
        )

    def get_whatsapp_accounts(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/meta/wecrm",
            params={"source_name": "WHATSAPP"},
            headers=self._org_header(),
        )

    def get_whatsapp_templates(
        self, account_id: str, host_name: str
    ) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/templates/v1/WhatsApp",
            params={"accountId": account_id, "host": host_name},
            headers=self._org_header(),
        )

    def get_push_notification_accounts(self) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/meta/wecrm",
            params={"source_name": "MOBILEPUSH"},
            headers=self._org_header(),
        )

    def get_push_notification_templates(
        self, account_id: str
    ) -> APIResponse:
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/templates/v1/MobilePush",
            params={"accountId": account_id},
            headers=self._org_header(),
        )

    # ── Central Communication ─────────────────────────────────────────

    def get_central_communication_by_meta_ids(
        self, meta_ids: List[str], user_id: Optional[int] = None
    ) -> APIResponse:
        headers: Dict[str, str] = {}
        if user_id:
            headers["X-CAP-REMOTE-USER"] = str(user_id)
        if self.client.org_id:
            headers["X-CAP-API-AUTH-ORG-ID"] = str(self.client.org_id)
        return self.client._get(
            f"{SERVICE_PATHS['CREATIVES']}/creatives/common/central-comms/meta-id/TRANSACTION",
            params={"metaIds": ",".join(meta_ids)},
            headers=headers or None,
        )
