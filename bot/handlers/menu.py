"""Pastki menyu tugmalari va ularga mos buyruqlar.

- ☀️ Bugungi vaziyatlar  (/bugun)  — kunlik 3 ta vaziyat, app.bot.daily_flow orqali
- 📊 Mening natijam      (/natija) — oxirgi natija va unga havola
- 👥 Do'stni taklif qilish        — shaxsiy taklif havolasi
- ℹ️ Yordam              (/yordam) — qisqa tushuntirish
"""

from __future__ import annotations

from dataclasses import dataclass

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.orm import Session

from app.bot import daily_flow
from app.config import settings
from app.personality.type_profiles_uz import TYPE_PROFILES_UZ
from app.services import daily_situation_service as daily
from bot.keyboards.main import BTN_HELP, BTN_INVITE, BTN_RESULT, BTN_TODAY, main_menu_keyboard
from bot.services.referrals import telegram_referral_url

router = Router(name="menu")

HELP_TEXT = (
    "ℹ️ Xarakterim qanday ishlaydi\n\n"
    "1. «🧠 Testni boshlash» — hayotiy vaziyatlarga o‘zingizdan kelib chiqib javob berasiz. "
    "To‘g‘ri yoki noto‘g‘ri javob yo‘q.\n"
    "2. Natijada xarakteringiz, kuchli tomonlaringiz, xatolaringiz va mos kasblar chiqadi. "
    "Boshlang‘ich natija bepul.\n"
    "3. «☀️ Bugungi vaziyatlar» — har kuni 3 ta yangi vaziyat. Boshqalar nima tanlaganini ko‘rasiz, "
    "🔥 seriyangiz o‘sadi.\n\n"
    "Buyruqlar:\n"
    "/start — bosh menyu\n"
    "/bugun — bugungi vaziyatlar\n"
    "/natija — mening natijam\n"
    "/test — testni shu chatda o‘tish\n"
    "/stop — kunlik vaziyatlarni to‘xtatish"
)

NO_RESULT_TEXT = (
    "Siz hali testdan o‘tmagansiz.\n\n"
    "Pastdagi «🧠 Testni boshlash» tugmasini bosing — natijangiz shu yerda saqlanadi."
)


def type_name(result_type: str | None) -> str:
    profile = TYPE_PROFILES_UZ.get((result_type or "").upper())
    return str(profile["name"]) if profile else ""


def start_text(first_name: str | None, result_type: str | None) -> str:
    """Bosh menyu matni. Testdan o'tgan odamga tipini eslatadi."""
    greeting = f"Assalomu alaykum, {first_name}! 👋" if first_name else "Assalomu alaykum! 👋"
    name = type_name(result_type)
    if name:
        return (
            f"{greeting}\n\n"
            f"Siz — «{name}» ({result_type}).\n\n"
            "☀️ Bugungi vaziyatlar tayyor: boshqalar nima tanlaganini ko‘ring "
            "va seriyangizni davom ettiring.\n"
            "Natijangizni qayta ko‘rish uchun «📊 Mening natijam» tugmasini bosing."
        )
    return (
        f"{greeting}\n\n"
        "Xarakterim hayotiy vaziyatlar orqali o‘zingizni yaxshiroq tanishga yordam beradi:\n"
        "• introvert yoki ekstravert ekaningiz\n"
        "• kuchli tomonlaringiz va ko‘p qiladigan xatolaringiz\n"
        "• sizga mos kasblar\n\n"
        "Bu IQ test emas, to‘g‘ri yoki noto‘g‘ri javob yo‘q. Boshlang‘ich natija bepul.\n\n"
        "Boshlash uchun pastdagi «🧠 Testni boshlash» tugmasini bosing."
    )


def latest_result_type(db: Session, telegram_id: int) -> str | None:
    session = daily.latest_completed_session(db, telegram_id)
    return session.result_type if session else None


@dataclass(frozen=True)
class _ResultView:
    text: str
    url: str | None


def result_view(db: Session, telegram_id: int) -> _ResultView:
    # Faqat shu Telegram akkauntga biriktirilgan natija: havolada sessiya tokeni bor.
    session = daily.latest_completed_session(db, telegram_id)
    if session is None:
        return _ResultView(NO_RESULT_TEXT, None)
    name = type_name(session.result_type)
    title = f"«{name}» ({session.result_type})" if name else str(session.result_type)
    text = (
        f"📊 Sizning natijangiz: {title}\n\n"
        "To‘liq natija — kuchli tomonlar, xatolar, mos kasblar — quyidagi tugmada."
    )
    url = f"{settings.public_base_url.rstrip('/')}/personality/result/{session.token}"
    return _ResultView(text, url)


def invite_text(telegram_id: int, result_type: str | None) -> str:
    link = telegram_referral_url(telegram_id)
    name = type_name(result_type)
    me = f"Men «{name}» ekanman. " if name else ""
    return (
        "👥 Do‘stingizni taklif qiling\n\n"
        "Quyidagi xabarni nusxalab, do‘stingizga yuboring:\n\n"
        f"{me}Sen qaysi tip ekansan? Hayotiy vaziyatlar asosidagi testdan o‘tib ko‘r: {link}"
    )


async def _run(fn):
    from app.bot.handlers import _run_db

    return await _run_db(fn)


@router.message(F.text == BTN_TODAY)
async def btn_today(message: Message) -> None:
    await daily_flow.cmd_today(message)


@router.message(Command("natija"))
@router.message(F.text == BTN_RESULT)
async def btn_result(message: Message) -> None:
    user = message.from_user
    if not user:
        return
    view = await _run(lambda db: result_view(db, user.id))
    markup = (
        InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="📖 Natijani ochish", url=view.url)]]
        )
        if view.url
        else None
    )
    await message.answer(view.text, reply_markup=markup)


@router.message(F.text == BTN_INVITE)
async def btn_invite(message: Message) -> None:
    user = message.from_user
    if not user:
        return
    result_type = await _run(lambda db: latest_result_type(db, user.id))
    await message.answer(invite_text(user.id, result_type), disable_web_page_preview=True)


@router.message(Command("yordam", "help"))
@router.message(F.text == BTN_HELP)
async def btn_help(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())
