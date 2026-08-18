"""
دیتابیس محلیِ مبتنی بر فایل JSON روی دیسک.

هیچ SQLite/Postgres/Redis استفاده نمی‌شود؛ تمام جفت‌های
(کد یکتا -> متن) در یک فایل JSON ساده روی دیسک نگهداری می‌شوند.
نوشتن روی دیسک به‌صورت atomic انجام می‌شود (نوشتن در یک فایل موقت در
همان دایرکتوری و سپس os.replace) تا در صورت قطع ناگهانیِ پروسه، فایل
دیتابیس کرپت نشود. یک asyncio.Lock هم مانع از نوشتنِ هم‌زمان چند
درخواست روی هم می‌شود.

⚠️ نکته‌ی مهم درباره‌ی دیپلوی روی Render:
دیسک سرویس‌های Web Service در Render به‌صورت پیش‌فرض *ephemeral* است؛
یعنی با هر ری‌دیپلوی یا ری‌استارت، هر چیزی که روی دیسک نوشته شده از
بین می‌رود. برای ماندگاریِ واقعیِ داده باید یک Persistent Disk به
سرویس متصل کنید (فیچر Render، در پلن‌های Starter به بالا) و مسیر آن
را در متغیر محیطی DB_FILE_PATH بدهید (جزئیات در README).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = "data/db.json"


class StorageError(Exception):
    """خطای عمومی هنگام خواندن یا نوشتنِ فایل دیتابیس."""


def _default_path() -> str:
    return os.environ.get("DB_FILE_PATH", DEFAULT_DB_PATH)


@dataclass
class LocalDatabase:
    path: str = field(default_factory=_default_path)
    _data: dict[str, str] = field(default_factory=dict)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _loaded: bool = False

    async def load(self) -> None:
        """در استارتاپ صدا زده می‌شود؛ فایل JSON را از دیسک می‌خواند."""
        directory = os.path.dirname(self.path) or "."
        os.makedirs(directory, exist_ok=True)

        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
            except (json.JSONDecodeError, OSError) as exc:
                logger.error(
                    "فایل دیتابیس (%s) قابل خواندن نبود (%s)؛ خالی در نظر گرفته شد",
                    self.path,
                    exc,
                )
                self._data = {}
        else:
            self._data = {}

        self._loaded = True
        logger.info("دیتابیس محلی بارگذاری شد: %d رکورد (مسیر: %s)", len(self._data), self.path)

    def _flush_sync(self) -> None:
        """نوشتنِ atomic روی دیسک: ابتدا فایل موقت، سپس جایگزینی فایل اصلی."""
        directory = os.path.dirname(self.path) or "."
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".db_", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, self.path)
        except OSError:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise

    async def _flush(self) -> None:
        try:
            # نوشتنِ فایل، I/O مسدودکننده است؛ در ترد جداگانه اجرا می‌شود
            # تا event loop اصلی بلاک نشود.
            await asyncio.to_thread(self._flush_sync)
        except OSError as exc:
            logger.exception("نوشتن فایل دیتابیس (%s) ناموفق بود", self.path)
            raise StorageError("امکان ذخیره‌سازی روی دیسک وجود نداشت") from exc

    async def add(self, code: str, text: str) -> None:
        async with self._lock:
            previous = self._data.get(code)
            self._data[code] = text
            try:
                await self._flush()
            except StorageError:
                if previous is None:
                    self._data.pop(code, None)
                else:
                    self._data[code] = previous
                raise

    async def get(self, code: str) -> Optional[str]:
        return self._data.get(code)

    async def remove(self, code: str) -> bool:
        async with self._lock:
            if code in self._data:
                del self._data[code]
                await self._flush()
                return True
            return False

    def __contains__(self, code: str) -> bool:
        return code in self._data

    @property
    def size(self) -> int:
        return len(self._data)
