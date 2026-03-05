from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Literal, Optional, Union

from ..constants import SERVICE_PATHS
from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class LoyaltyAPI:
    """API methods for Loyalty Program configurations

    Response pattern: ``{"success": true, "status": 200, "result": ...}``
    Access unwrapped data via ``response.data``.
    """

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = SERVICE_PATHS["LOYALTY"]

    def get_loyalty_programs(self) -> APIResponse:
        """Get all loyalty programs.

        ``response.data`` → list of program dicts, each containing:
        ``id``, ``name``, ``description``, ``isActive``,
        ``redeemablePointCategoryId``, ``pointsCurrencyRatio``, etc.
        """
        return self.client._get(f"{self.base_path}/programs")

    def get_loyalty_program_by_id(self, program_id: int) -> APIResponse:
        """Get a loyalty program by ID.

        ``response.data`` → single program dict with fields:
        ``id``, ``name``, ``description``, ``isActive``,
        ``slabUpgradeMode``, ``redeemablePointCategoryId``, etc.
        """
        return self.client._get(f"{self.base_path}/programs/{program_id}")

    def get_all_partner_programs_by_lp_id(self, program_id: int) -> APIResponse:
        """Get partner programs linked to a loyalty program.

        ``response.data`` → list of partner program dicts, each containing:
        ``partnerProgramId``, ``partnerProgramName``, ``description``,
        ``partnerProgramUniqueIdentifier``, ``partnerProgramType``, etc.
        """
        return self.client._get(
            f"{self.base_path}/programs/partner-programs/{program_id}"
        )

    def get_all_tiers_by_lp_id(self, program_id: int) -> APIResponse:
        """Get tiers for a loyalty program.

        ``response.data`` → list of tier dicts, each containing:
        ``id``, ``programId``, ``serialNumber``, ``name``, ``description``.
        """
        return self.client._get(f"{self.base_path}/programs/tiers/{program_id}")

    def get_strategies(self, program_id: int) -> APIResponse:
        """Get point strategies for a loyalty program.

        ``response.data`` → dict with ``strategyValue.pointsAllocation`` list,
        each entry containing: ``id``, ``programId``, ``name``,
        ``strategyTypeId``, ``propertyValues``, ``owner``, etc.
        """
        return self.client._get(f"{self.base_path}/strategy/points/{program_id}")

    def get_liability_owners(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/liability/liabilityOwners")

    def get_custom_fields(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/settings/custom-field")

    def get_ruleset_scoping(
        self, scope_type: Literal["CustomerCluster", "EventSource"]
    ) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/workflows/rulesets-scoping/scope",
            params={"type": scope_type},
        )

    def get_org_labels(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/workflows/org-labels")

    def get_event_types(
        self,
        program_id: Union[int, Literal["TESSERACT"]],
        source: Optional[Literal["PROMOTION"]] = None,
    ) -> APIResponse:
        """Get event types for a loyalty program.

        ``response.data`` → list of event type dicts, each containing:
        ``key``, ``name``, ``description``, ``category``, ``iconType``.
        """
        params: Dict[str, Any] = {}
        if source:
            params["source"] = source
        return self.client._get(
            f"{self.base_path}/workflows/event-types/{program_id}",
            params=params or None,
        )

    def list_promotions(self, limit: int, offset: int) -> APIResponse:
        """List EMF promotions.

        ``response.data`` → list of promotion dicts, each containing:
        ``id``, ``name``, ``promotionStatus``, ``promotionType``,
        ``programId``, ``programName``, ``startDate``, ``endDate``, etc.
        """
        headers = self._org_header()
        return self.client._get(
            f"{SERVICE_PATHS['EMF']}/programs/promotions/list",
            params={"limit": limit, "offset": offset},
            headers=headers,
        )

    def get_promotion(self, promotion_id: int, program_id: int) -> APIResponse:
        url = f"{SERVICE_PATHS['EMF']}/programs/{program_id}/promotions/{promotion_id}/get"
        return self.client._get(url, headers=self._org_header())

    def get_liability_split(self, promotion_id: int) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/liability/liabilityOwnersForComponent/PROMOTION/{promotion_id}"
        )

    def get_line_item_extended_fields(self, program_id: int) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/trackers/extendedFields/{program_id}/LINEITEM_EXTENDED_FIELD",
            params={"allowedFieldTypes": "DATETIME,DATE,INTEGER,STRING,BOOLEAN,DOUBLE"},
        )

    def get_txn_extended_fields(self, program_id: int) -> APIResponse:
        """Get transaction (bill) extended fields.

        ``response.data`` → dict with ``BILL_EXTENDED_FIELD`` key containing
        a list of field dicts: ``id``, ``name``, ``label``, ``dataType``, etc.
        """
        return self.client._get(
            f"{self.base_path}/trackers/extendedFields/{program_id}/BILL_EXTENDED_FIELD",
            params={"allowedFieldTypes": "DATETIME,DATE,INTEGER,STRING,BOOLEAN,DOUBLE"},
        )

    def get_customer_extended_fields(self, program_id: int) -> APIResponse:
        """Get customer extended fields.

        ``response.data`` → dict with ``CUSTOMER_EXTENDED_FIELD`` key
        containing a list of field dicts: ``id``, ``name``, ``label``,
        ``dataType``, etc.
        """
        return self.client._get(
            f"{self.base_path}/trackers/extendedFields/{program_id}/CUSTOMER_EXTENDED_FIELD",
            params={"allowedFieldTypes": "DATETIME,DATE,INTEGER,STRING,BOOLEAN,DOUBLE"},
        )

    def get_alternate_currencies(self, program_id: int) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/alternateCurrency/{program_id}",
            params={"pageSize": 1000, "pageNum": 0},
        )

    def get_subscription_partner_programs(self, program_id: int) -> APIResponse:
        return self.client._get(f"{self.base_path}/partner-program/{program_id}")

    def get_tender_combination_types(self, garbage_id: int) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/strategy/tender-combination/types/{garbage_id}"
        )

    def _org_header(self) -> Optional[Dict[str, str]]:
        if self.client.org_id:
            return {"X-CAP-API-AUTH-ORG-ID": str(self.client.org_id)}
        return None
