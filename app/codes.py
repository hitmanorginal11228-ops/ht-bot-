"""تولید کدهای یکتا و امن برای لینک‌های استارت."""

from __future__ import annotations

import secrets
import string
from typing import Container

_ALPHABET = string.ascii_letters + string.digits
_CODE_LENGTH = 10  # ~59 بیت آنتروپی؛ عملاً غیرقابل حدس


def generate_unique_code(existing: Container[str]) -> str:
    """یک کد تصادفیِ امن (secrets، نه random) تولید می‌کند که در existing نباشد."""
    while True:
        code = "".join(secrets.choice(_ALPHABET) for _ in range(_CODE_LENGTH))
        if code not in existing:
            return code
