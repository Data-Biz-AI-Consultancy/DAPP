import os
import secrets
from typing import Optional

from fastapi import Header, HTTPException, status

_WEAK_KEYS = frozenset(
    {
        "",
        "change-me-local-only",
        "test-ci-key",
        "ci-validate-not-for-prod",
    }
)


def enforce_api_key(
    x_api_key: Optional[str] = None,
    authorization: Optional[str] = None,
) -> None:
    """Accept ``X-API-Key`` and/or ``Authorization: Bearer`` equal to ``DAPP_API_KEY``."""
    expected = os.getenv("DAPP_API_KEY", "").strip()
    env = os.getenv("DAPP_ENV", "development").strip().lower()

    if not expected:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="DAPP_API_KEY is not configured",
        )

    if env == "production" and expected in _WEAK_KEYS:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="DAPP_API_KEY is unsafe for production",
        )

    presented = _presented_keys(x_api_key, authorization)
    if not any(_keys_match(item, expected) for item in presented):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key",
        )


def require_api_key(
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    authorization: Optional[str] = Header(default=None),
) -> None:
    enforce_api_key(x_api_key, authorization)


def _presented_keys(
    x_api_key: Optional[str],
    authorization: Optional[str],
) -> list[str]:
    found: list[str] = []
    if x_api_key and x_api_key.strip():
        found.append(x_api_key.strip())
    if authorization:
        scheme, _, token = authorization.strip().partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            found.append(token.strip())
    return found


def _keys_match(presented: str, expected: str) -> bool:
    if len(presented) != len(expected):
        return False
    return secrets.compare_digest(presented, expected)
