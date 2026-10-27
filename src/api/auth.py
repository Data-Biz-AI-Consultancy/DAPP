import os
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


def require_api_key(x_api_key: Optional[str] = Header(default=None, alias="X-API-Key")) -> None:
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

    if not x_api_key or x_api_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key",
        )
