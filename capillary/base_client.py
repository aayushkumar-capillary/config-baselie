import uuid
from typing import Any, Dict, Optional

import requests

from .config import Config
from .exceptions import APIError
from .response import APIResponse


class BaseAPIClient:
    """Base API client with authentication and request handling"""

    IRIS_PATH_MARKERS = ("/iris/", "/adiona/", "/nse/", "/core/v1/")

    def __init__(
        self,
        host: str,
        token: Optional[str] = None,
        org_id: Optional[int] = None,
    ):
        self.host = host.rstrip("/")
        self.token = token
        self.org_id = org_id
        self.base_url = f"https://{self.host}"
        self.session = requests.Session()
        self._update_headers()

    def _update_headers(self):
        headers: Dict[str, str] = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if self.org_id:
            headers["X-CAP-API-AUTH-ORG-ID"] = str(self.org_id)
        self.session.headers.update(headers)

    def set_token(self, token: str):
        self.token = token
        self._update_headers()

    def set_org_id(self, org_id: int):
        self.org_id = org_id
        self._update_headers()

    def _is_iris_endpoint(self, url: str) -> bool:
        return any(marker in url for marker in self.IRIS_PATH_MARKERS)

    def _prepare_headers_for_iris(
        self, url: str, headers: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Prepare headers; converts Bearer token to Cookie format for IRIS endpoints."""
        request_headers = dict(self.session.headers)
        if headers:
            request_headers.update(headers)

        if not self._is_iris_endpoint(url):
            return request_headers

        org_id = (
            request_headers.get("X-CAP-API-AUTH-ORG-ID")
            or (str(self.org_id) if self.org_id else None)
        )
        if not org_id:
            raise APIError(
                "org_id is required for IRIS/ADIONA endpoints but was not set. "
                "Call set_org_id() first."
            )
        org_id = str(org_id)
        request_headers["X-CAP-API-AUTH-ORG-ID"] = org_id
        request_headers["X-CAP-ORG"] = org_id

        token = None
        auth_header = request_headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.removeprefix("Bearer ")
        elif self.token:
            token = self.token

        if not token:
            raise APIError(
                "Authentication token is required for IRIS/ADIONA endpoints "
                "but was not found. Call auth() first."
            )

        request_headers["Cookie"] = f"CT={token}; OID={org_id}"
        request_headers.pop("Authorization", None)

        # Cloudflare may block python-requests User-Agent
        request_headers["User-Agent"] = (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        request_headers.setdefault("X-CAP-REQUEST-ID", str(uuid.uuid4()))

        return request_headers

    @staticmethod
    def _validate_response(data: Any, status_code: int) -> None:
        if not isinstance(data, dict):
            return
        if data.get("success") is False:
            raise APIError(
                f"API returned success=False: {data.get('message', 'Unknown error')}",
                status_code=status_code,
                response=data,
            )
        # If top-level "success" is explicitly True, trust it
        if data.get("success") is True:
            return
        status = data.get("status")
        if isinstance(status, dict):
            if status.get("success") is False or status.get("isError") is True:
                raise APIError(
                    f"API returned error: {status.get('message', 'Unknown error')}",
                    status_code=status.get("code", status_code),
                    response=data,
                )

    def _resolve_url(self, url: str) -> str:
        if not url.startswith("http"):
            return f"{self.base_url}{url}"
        return url

    def _request(
        self,
        method: str,
        url: str,
        params: Optional[Dict] = None,
        json: Optional[Dict] = None,
        headers: Optional[Dict] = None,
    ) -> APIResponse:
        url = self._resolve_url(url)
        request_headers = self._prepare_headers_for_iris(url, headers)
        use_direct = self._is_iris_endpoint(url)

        try:
            requester = requests if use_direct else self.session
            response = requester.request(
                method, url, params=params, json=json,
                headers=request_headers, timeout=30,
            )
            response.raise_for_status()
            try:
                data = response.json()
                self._validate_response(data, response.status_code)
                return APIResponse.from_raw(data)
            except ValueError:
                return APIResponse.from_raw({"text": response.text})
        except requests.exceptions.HTTPError as e:
            raise APIError(
                f"HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
                response=response.text,
            ) from e
        except requests.exceptions.RequestException as e:
            raise APIError(f"Request failed: {str(e)}") from e

    def _get(
        self,
        url: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
    ) -> APIResponse:
        return self._request("GET", url, params=params, headers=headers)

    def _post(
        self,
        url: str,
        json: Optional[Dict] = None,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
    ) -> APIResponse:
        return self._request("POST", url, params=params, json=json, headers=headers)

    def _get_binary(
        self,
        url: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
    ) -> bytes:
        url = self._resolve_url(url)
        request_headers = {}
        if headers:
            request_headers.update(headers)
        try:
            response = self.session.get(
                url, params=params, headers=request_headers, timeout=30
            )
            response.raise_for_status()
            return response.content
        except requests.exceptions.HTTPError as e:
            raise APIError(
                f"HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
                response=response.text,
            ) from e
        except requests.exceptions.RequestException as e:
            raise APIError(f"Request failed: {str(e)}") from e

    def auth(
        self,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ) -> Optional[str]:
        username = username or Config.API_USERNAME
        password = password or Config.API_PASSWORD
        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        for path in ("/arya/api/v1/auth/login", "/api/v1/auth/login"):
            try:
                resp = requests.post(
                    f"{self.base_url}{path}",
                    json={"username": username, "password": password},
                    headers=headers,
                    timeout=30,
                )
                if resp.status_code == 404:
                    continue
                resp.raise_for_status()
                data = resp.json()
                token = data.get("token")
                if token:
                    self.set_token(token)
                    return token
            except requests.exceptions.RequestException:
                continue
        return None
