"""
هندلرهای مخصوص مالک ربات.

این روتر در main.py با یک فیلتر سطح-روتر محدود می‌شود که فقط پیام‌های
چت خصوصیِ خودِ مالک را عبور می‌دهد؛ بنابراین کاربران عادی هرگز به این
هندلرها (و در نتیجه به ساخت لینک) دسترسی ندارند.
"""

from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from app.codes import generate_unique_code
from app.storage import LocalDatabase, StorageError

logger = logging.getLogger(__name__)
router = Router(name="owner")


@router.message(Command("stats"))
async def stats(message: Message, db: LocalDatabase) -> None:
    await message.answer(f"📊 تعداد کدهای ذخیره‌شده: {db.size}")


@router.message(Command("del"))
async def delete_code(
    message: Message, db: LocalDatabase, command: CommandObject
) -> None:
    code = (command.args or "").strip()
    if not code:
        await message.answer("استفاده: /del <code>")
        return
    removed = await db.remove(code)
    await message.answer("✅ حذف شد." if removed else "کدی با این مشخصات پیدا نشد.")


@router.message(Command("help"))
async def owner_help(message: Message) -> None:
    await message.answer(
        "👑 پنل مالک\n\n"
        "برای ساخت لینک اختصاصی، کافی است یک متنِ ساده (بدون /) برای من "
        "بفرستید؛ یک لینک استارت یکتا برایش می‌سازم.\n\n"
        "دستورات:\n"
        "/stats - تعداد کدهای ذخیره‌شده\n"
        "/del <code> - حذف یک کد"
    )


@router.message(F.text & ~F.text.startswith("/"))
async def create_link(message: Message, db: LocalDatabase, bot: Bot) -> None:
    """هر متن ساده‌ای که مالک بفرستد، تبدیل به یک لینک اختصاصی می‌شود."""
    text = message.text
    if text is None or not text.strip():
        return

    code = generate_unique_code(db)
    try:
        await db.add(code, text)
    except StorageError as exc:
        await message.answer(f"⚠️ {exc}")
        return

    bot_info = await bot.get_me()
    link = f"https://t.me/{bot_info.username}?start={code}"
    await message.answer(
        "✅ متن ذخیره شد.\n"
        f"🔑 کد: <code>{code}</code>\n"
        f"🔗 لینک اختصاصی:\n{link}"
    )
    logger.info("کد جدید '%s' توسط مالک ساخته شد", code)
