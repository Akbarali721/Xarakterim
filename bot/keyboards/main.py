"""Bot klaviaturalari."""

from __future__ import annotations

import logging

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, WebAppInfo

from app.config import settings

logger = logging.getLogger(__name__)

# Pastki menyu tugmalari. Matnlar handlerlarda ham shu konstantalar orqali tekshiriladi.
BTN_TEST = "🧠 Testni boshlash"
BTN_TODAY = "☀️ Bugungi vaziyatlar"
BTN_RESULT = "📊 Mening natijam"
BTN_INVITE = "👥 Do‘stni taklif qilish"
BTN_HELP = "ℹ️ Yordam"


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    info = settings.web_app_url_debug()
    web_app_url = info["final"]

    logger.info(
        "Telegram WebApp tugmasi URL | final=%s | manba=%s | "
        "WEB_APP_URL=%s | PUBLIC_BASE_URL=%s | normalize_oldin=%s",
        web_app_url,
        info["source"],
        info["WEB_APP_URL"],
        info["PUBLIC_BASE_URL"],
        info["raw_before_normalize"],
    )

    # Telefon raqam so'rash tugmasi asosiy menyudan olindi: birinchi ekrandagi raqam
    # so'rovi yangi foydalanuvchini cho'chitadi. Raqam yuborilsa, contact handleri
    # uni baribir qabul qiladi.
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_TEST, web_app=WebAppInfo(url=web_app_url))],
            [KeyboardButton(text=BTN_TODAY), KeyboardButton(text=BTN_RESULT)],
            [KeyboardButton(text=BTN_INVITE), KeyboardButton(text=BTN_HELP)],
        ],
        resize_keyboard=True,
    )
