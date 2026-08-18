"""
نقطه‌ی ورود برنامه.

یک وب‌سرور aiohttp بالا می‌آید که:
  1) آپدیت‌های تلگرام را از طریق webhook روی مسیر WEBHOOK_PATH دریافت می‌کند
  2) یک مسیر GET /health برای health-check / keep-alive روی Render دارد

اجرا با: python -m app.main
"""

from __future__ import annotations

import logging
import sys

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import ErrorEvent
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from app.config import Settings, load_settings
from app.handlers import owner, user
from app.storage import LocalDatabase

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def health(_request: web.Request) -> web.Response:
    return web.Response(text="ok")


def build_dispatcher(settings: Settings, db: LocalDatabase) -> Dispatcher:
    dp = Dispatcher()
    dp["db"] = db

    # فیلتر سطح-روتر: فقط پیام‌های چت خصوصیِ خودِ مالک وارد owner.router می‌شوند.
    def _is_owner_private_chat(message) -> bool:
        return (
            message.chat.type == "private"
            and message.from_user is not None
            and message.from_user.id == settings.owner_id
        )

    owner.router.message.filter(_is_owner_private_chat)

    dp.include_router(owner.router)
    dp.include_router(user.router)

    @dp.errors()
    async def on_error(event: ErrorEvent) -> bool:
        # هیچ خطایی نباید کل پردازش webhook را متوقف کند؛ فقط لاگ می‌شود
        # و در صورت امکان پیام مناسبی به کاربر برگردانده می‌شود.
        logger.exception(
            "خطای پردازش‌نشده هنگام هندل کردن آپدیت: %s", event.exception
        )
        update = event.update
        if update.message is not None:
            try:
                await update.message.answer("⚠️ خطایی رخ داد؛ لطفاً دوباره تلاش کنید.")
            except Exception:
                logger.exception("ارسال پیام خطا هم ناموفق بود")
        return True

    return dp


def create_app() -> web.Application:
    settings = load_settings()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    db = LocalDatabase(path=settings.db_file_path)
    dp = build_dispatcher(settings, db)

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)

    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=settings.webhook_secret,
    ).register(app, path=settings.webhook_path)

    setup_application(app, dp, bot=bot)

    async def _on_startup(_app: web.Application) -> None:
        try:
            await db.load()
        except Exception:
            logger.exception("بارگذاری دیتابیس با خطا مواجه شد؛ با دیتابیس خالی ادامه می‌دهیم")
        await bot.set_webhook(
            url=settings.webhook_url,
            secret_token=settings.webhook_secret,
            drop_pending_updates=True,
        )
        logger.info("Webhook تنظیم شد روی %s", settings.webhook_url)

    async def _on_cleanup(_app: web.Application) -> None:
        await bot.delete_webhook()
        await bot.session.close()
        logger.info("Webhook حذف و سشن بات بسته شد")

    app.on_startup.append(_on_startup)
    app.on_cleanup.append(_on_cleanup)

    return app


def main() -> None:
    settings = load_settings()
    app = create_app()
    web.run_app(app, host=settings.web_server_host, port=settings.web_server_port)


if __name__ == "__main__":
    main()
