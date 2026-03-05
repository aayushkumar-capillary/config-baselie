from __future__ import annotations

from typing import TYPE_CHECKING

from ..response import APIResponse

if TYPE_CHECKING:
    from ..base_client import BaseAPIClient


class RAGAPI:
    """API methods for RAG (Retrieval Augmented Generation) and document sources"""

    def __init__(self, client: BaseAPIClient):
        self.client = client
        self.base_path = "/ask-aira/copilot"

    def get_contexts(self) -> APIResponse:
        return self.client._get(f"{self.base_path}/get_contexts")

    def get_context_attachment_file(
        self, context_name: str, file_name: str
    ) -> bytes:
        return self.client._get_binary(
            f"{self.base_path}/get_context_attachment_file",
            params={"context_name": context_name, "file_name": file_name},
        )

    def get_inference_view(self, inference_id: str) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/get_inference_view",
            params={"inference_id": inference_id},
        )

    def download_org_payloads(self, org_id: str, version: str) -> APIResponse:
        return self.client._get(
            f"{self.base_path}/download_org_payloads",
            params={"org_id": org_id, "version": version},
        )
