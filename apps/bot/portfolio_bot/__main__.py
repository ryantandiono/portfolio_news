from __future__ import annotations

import logging

from telegram.ext import ApplicationBuilder, CommandHandler

from portfolio_api.config import settings
from portfolio_api.database import init_db
from portfolio_bot import commands

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def build_application():
    if not settings.telegram_bot_token:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in .env")
    if settings.telegram_allowed_chat_id == 0:
        raise RuntimeError("Set TELEGRAM_ALLOWED_CHAT_ID in .env")

    async def _post_init(application) -> None:
        await init_db()

    app = (
        ApplicationBuilder()
        .token(settings.telegram_bot_token)
        .post_init(_post_init)
        .build()
    )
    app.add_handler(CommandHandler("start", commands.start))
    app.add_handler(CommandHandler("holdings", commands.holdings))
    app.add_handler(CommandHandler("set", commands.set_holdings))
    app.add_handler(CommandHandler("buy", commands.buy))
    app.add_handler(CommandHandler("sell", commands.sell))
    app.add_handler(CommandHandler("report", commands.report))
    return app


def main() -> None:
    app = build_application()
    logger.info("Starting portfolio Telegram bot")
    app.run_polling()


if __name__ == "__main__":
    main()
