"""بارگذاری تنظیمات ربات از متغیرهای محیطی."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    bot_token: str
    owner_id: int
    webhook_base_url: str
    webhook_path: str
    webhook_secret: str
    web_server_host: str
    web_server_port: int
    db_file_path: str

    @property
    def webhook_url(self) -> str:
        return f"{self.webhook_base_url.rstrip('/')}{self.webhook_path}"


def load_settings() -> Settings:
    """
    متغیرهای محیطی مورد نیاز:

    BOT_TOKEN         توکن ربات از @BotFather (اجباری)
    OWNER_ID          آیدی عددی مالک ربات (اجباری)
    WEBHOOK_BASE_URL  آدرس عمومی سرویس روی Render، مثل:
                      https://my-bot.onrender.com (اجباری)
    WEBHOOK_PATH      مسیر webhook (پیش‌فرض: /webhook)
    WEBHOOK_SECRET    یک رشته‌ی دلخواه برای اعتبارسنجی درخواست‌های
                      واقعی تلگرام (پیش‌فرض: مقدار ثابت - توصیه می‌شود
                      خودتان مقدار تصادفی تنظیم کنید)
    PORT              پورتی که Render به‌صورت خودکار تزریق می‌کند
    DB_FILE_PATH      مسیر فایل JSON دیتابیس محلی (پیش‌فرض: data/db.json).
                      برای ماندگاری واقعی روی Render باید این مسیر روی
                      یک Persistent Disk متصل‌شده به سرویس باشد، وگرنه
                      با هر ری‌دیپلوی/ری‌استارت پاک می‌شود.
    """

    try:
        bot_token = os.environ["BOT_TOKEN"]
        owner_id = int(os.environ["OWNER_ID"])
        webhook_base_url = os.environ["WEBHOOK_BASE_URL"]
    except KeyError as exc:
        raise RuntimeError(
            f"متغیر محیطی ضروری تنظیم نشده است: {exc}. "
            "BOT_TOKEN, OWNER_ID و WEBHOOK_BASE_URL باید ست شوند."
        ) from exc
    except ValueError as exc:
        raise RuntimeError("OWNER_ID باید یک عدد صحیح (آیدی عددی تلگرام) باشد") from exc

    return Settings(
        bot_token=bot_token,
        owner_id=owner_id,
        webhook_base_url=webhook_base_url,
        webhook_path=os.environ.get("WEBHOOK_PATH", "/webhook"),
        webhook_secret=os.environ.get("WEBHOOK_SECRET", "please-change-this-secret"),
        web_server_host=os.environ.get("WEB_SERVER_HOST", "0.0.0.0"),
        web_server_port=int(os.environ.get("PORT", 8080)),
        db_file_path=os.environ.get("DB_FILE_PATH", "data/db.json"),
    )
