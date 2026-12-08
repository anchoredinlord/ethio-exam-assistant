"""
Security utilities.

Telegram webhook secret token verification:
When we register our webhook we pass a secret token to Telegram.
Telegram includes that token in every POST request as:
    X-Telegram-Bot-Api-Secret-Token: <token>
We verify it here to reject any request that did not come from Telegram.

Admin authorisation:
Checks whether a Telegram user ID belongs to an admin.
"""

import hmac
from typing import Optional

from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def verify_webhook_secret(secret_token: Optional[str]) -> bool:
    """
    Compare the incoming secret token against the configured value.
    Uses hmac.compare_digest to prevent timing attacks.
    """
    if not settings.webhook_secret:
        # No secret configured — skip verification (dev convenience only)
        logger.warning("webhook_secret_not_configured")
        return True

    if not secret_token:
        return False

    return hmac.compare_digest(secret_token, settings.webhook_secret)


async def require_webhook_auth(request: Request) -> None:
    """
    FastAPI dependency that rejects requests without a valid webhook secret.
    Attach to the webhook endpoint with Depends(require_webhook_auth).
    """
    token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if not verify_webhook_secret(token):
        logger.warning(
            "webhook_auth_failed",
            remote_ip=request.client.host if request.client else "unknown",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid webhook secret",
        )


def is_admin(telegram_user_id: int) -> bool:
    """Return True if the Telegram user ID is in the admin list."""
    return telegram_user_id in settings.admin_ids
