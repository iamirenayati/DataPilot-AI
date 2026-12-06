"""Persian & English query normalization and domain synonym resolution."""
from __future__ import annotations

import re

_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_ARABIC_CHARS = str.maketrans({
    "ي": "ی",
    "ى": "ی",
    "ئ": "ی",
    "ك": "ک",
    "ة": "ه",
    "أ": "ا",
    "إ": "ا",
    "ؤ": "و",
    "\u200c": " ",  # ZWNJ -> space for token matching
    "\u200f": "",
    "\u200e": "",
})


def normalize_text(text: str) -> str:
    """Normalize Persian/Arabic variants, digits, punctuation, and whitespace."""
    if not text:
        return ""
    s = text.translate(_PERSIAN_DIGITS).translate(_ARABIC_CHARS)
    s = s.replace("؟", "?").replace("،", ",")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def normalize_for_matching(text: str) -> str:
    """Lowercase normalized string optimized for intent/synonym matching."""
    s = normalize_text(text).lower()
    # Normalize common colloquial Persian suffixes/tokens
    replacements = {
        "کدوم": "کدام",
        "چقد": "چقدر",
        "سفارش ها": "سفارشها",
        "سفارش‌ها": "سفارشها",
        "ماه پیش": "ماه گذشته",
        "ماه قبل": "ماه گذشته",
        "اخیر": "گذشته",
        "6 ماه گذشته": "last 6 months",
        "شش ماه گذشته": "last 6 months",
        "دلایل": "دلیل",
        "reasons": "reason",
        "نرخ برگشت": "نرخ مرجوعی",
        "برگشتی": "مرجوعی",
        "لغو شده": "لغوشده",
        "دیرکرد": "تاخیر",
        "دیر رسیدن": "تاخیر",
        "تاخیر در": "تاخیر",
        "تأخیر": "تاخیر",
        "خرید دوباره": "خرید مجدد",
        "تکرار خرید": "خرید مجدد",
    }
    for src, dst in replacements.items():
        s = re.sub(rf"(?<!\w){re.escape(src)}(?!\w)", dst, s) if src in {"اخیر", "دلایل", "reasons"} else s.replace(src, dst)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def detect_language(text: str) -> str:
    """Return 'fa' if Persian/Arabic script characters appear, else 'en'."""
    if re.search(r"[\u0600-\u06FF]", text or ""):
        return "fa"
    return "en"
