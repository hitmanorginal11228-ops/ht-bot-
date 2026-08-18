"""هندلرهای مربوط به کاربران عادی."""

from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message

from app.storage import LocalDatabase

logger = logging.getLogger(__name__)
router = Router(name="user")


@router.message(CommandStart(deep_link=True))
async def start_with_payload(
    message: Message, command: CommandObject, db: LocalDatabase
) -> None:
    """کاربر از طریق لینک اختصاصی (?start=CODE) وارد شده است."""
    code = (command.args or "").strip()
    if not code:
        await message.answer("⛔️ لینک نامعتبر است.")
        return

    text = await db.get(code)
    if text is None:
        await message.answer(
            "⛔️ این لینک نامعتبر یا منقضی‌شده است.\n"
            "لطفاً از صاحب لینک، لینک جدید بخواهید."
        )
        logger.info(
            "تلاش با کد نامعتبر '%s' از کاربر %s", code, message.from_user.id
        )
        return

    await message.answer(text)
    logger.info(
        "محتوای کد '%s' برای کاربر %s ارسال شد", code, message.from_user.id
    )


@router.message(CommandStart())
async def start_plain(message: Message) -> None:
    """استارت بدون کد (لینک عمومی ربات)."""
    await message.answer(
        "سلام! 👋\n"
        "برای دریافت محتوا باید از طریق یک لینک اختصاصی وارد شوید."
    )
