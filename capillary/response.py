from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union


# Unwrap priority: the first key found in this order wins
_PAYLOAD_KEYS = ("result", "entity", "data", "response")


@dataclass(frozen=True)
class APIResponse:
    """Normalized wrapper around every Capillary API response.

    Attributes:
        raw:         The full, untouched JSON dict (or list) returned by the API.
        data:        The *unwrapped* payload extracted from the envelope.
                     Depending on the API, this is the value of ``result``,
                     ``entity``, ``data``, or ``response`` from the raw dict.
                     If none of those keys exist, ``data`` equals ``raw``.
        success:     Whether the API considers the call successful.
        status_code: Status code extracted from the response body (not HTTP).
        message:     Human-readable message from the response, if any.
        warnings:    List of warning strings from the response, if any.
    """

    raw: Union[Dict[str, Any], List[Any]]
    data: Any = field(default=None)
    success: bool = field(default=True)
    status_code: Optional[int] = field(default=None)
    message: Optional[str] = field(default=None)
    warnings: List[Any] = field(default_factory=list)

    @classmethod
    def from_raw(cls, raw: Any) -> APIResponse:
        """Build an ``APIResponse`` from the raw JSON returned by the API.

        Auto-detects envelope pattern and unwraps accordingly:
          * ``{"success": ..., "status": 200, "result": X}``  →  data = X
          * ``{"entity": X, "warnings": [...]}``               →  data = X
          * ``{"data": X}``                                    →  data = X
          * ``{"status": {...}, "response": X}``               →  data = X
          * bare list ``[...]``                                →  data = raw
          * unknown dict                                       →  data = raw
        """
        if isinstance(raw, list):
            return cls(raw=raw, data=raw)

        if not isinstance(raw, dict):
            return cls(raw=raw, data=raw)

        success = _extract_success(raw)
        status_code = _extract_status_code(raw)
        message = _extract_message(raw)
        warnings = raw.get("warnings", [])

        data = _unwrap_payload(raw)

        return cls(
            raw=raw,
            data=data,
            success=success,
            status_code=status_code,
            message=message,
            warnings=warnings if isinstance(warnings, list) else [],
        )

    def __getitem__(self, key: str) -> Any:
        """Allow dict-style access on the *raw* response for backward compat."""
        if isinstance(self.raw, dict):
            return self.raw[key]
        raise TypeError(f"APIResponse.raw is a {type(self.raw).__name__}, not a dict")

    def get(self, key: str, default: Any = None) -> Any:
        """Dict-like ``.get()`` on the raw response for backward compat."""
        if isinstance(self.raw, dict):
            return self.raw.get(key, default)
        return default


# ── internal helpers ──────────────────────────────────────────────────


def _unwrap_payload(raw: Dict[str, Any]) -> Any:
    for key in _PAYLOAD_KEYS:
        if key in raw:
            return raw[key]
    if "text" in raw and len(raw) == 1:
        return raw["text"]
    return raw


def _extract_success(raw: Dict[str, Any]) -> bool:
    if "success" in raw:
        return bool(raw["success"])
    status = raw.get("status")
    if isinstance(status, dict):
        if "success" in status:
            return bool(status["success"])
        code = status.get("code")
        if code is not None:
            return code in (200, 201)
    return True


def _extract_status_code(raw: Dict[str, Any]) -> Optional[int]:
    status = raw.get("status")
    if isinstance(status, int):
        return status
    if isinstance(status, dict):
        code = status.get("code")
        if isinstance(code, int):
            return code
    return None


def _extract_message(raw: Dict[str, Any]) -> Optional[str]:
    if "message" in raw:
        return str(raw["message"])
    status = raw.get("status")
    if isinstance(status, dict) and "message" in status:
        return str(status["message"])
    return None
