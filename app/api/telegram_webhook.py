"""
Telegram webhook endpoint.

POST /webhook  — Telegram posts every update here.

Security:
  Telegram includes the X-Telegram-Bot-Api-Secret-Token header on every
  request if we configured a secret when registering the webhook.
  require_webhook_auth() rejects requests without the correct token.

Processing:
  We deserialise the JSON body into a telegram.Update object and pass it
  to our bot Application's process_update(). The Application dispatches it
  to the appropriate registered handler asynchronously.

Important:
  We always return 200 OK quickly. If we return 4xx or 5xx, Telegram will
  retry the update multiple times, potentially causing duplicate processing.
  Errors are caught and logged, but we still return 200 to Telegram.
"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from telegram import Update

from app.core.security import require_webhook_auth
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post(
    "/webhook",
    dependencies=[Depends(require_webhook_auth)],
    tags=["Telegram"],
    include_in_schema=False,  # Hide from API docs — not a public endpoint
)
async def telegram_webhook(request: Request) -> JSONResponse:
    """
    Receive a Telegram update and dispatch it to the bot application.

    The bot Application instance is stored on app.state.bot_app
    during startup (see main.py lifespan).
    """
    try:
        # Parse the JSON body Telegram sends
        data = await request.json()

        # Get the bot application from FastAPI's app state
        bot_app = request.app.state.bot_app

        if bot_app is None:
            logger.error("webhook_received_but_bot_not_initialised")
            return JSONResponse(content={"ok": True})

        # Deserialise into a telegram.Update object
        update = Update.de_json(data=data, bot=bot_app.bot)

        # Dispatch to handlers
        await bot_app.process_update(update)

        logger.debug(
            "webhook_update_processed",
            update_id=update.update_id,
            update_type=_get_update_type(update),
        )

    except Exception as exc:
        # Log the error but always return 200 to prevent Telegram retries
        logger.error("webhook_processing_error", error=str(exc), exc_info=True)

    return JSONResponse(content={"ok": True})


def _get_update_type(update: Update) -> str:
    """Return a string describing what kind of update this is (for logging)."""
    if update.message:
        return f"message:{update.message.text[:20] if update.message.text else 'non-text'}"
    if update.callback_query:
        return f"callback:{update.callback_query.data}"
    return "other"
