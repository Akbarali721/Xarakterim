"""Bot bosh menyusi: salomlashuv matni, tugmalar va ularning javoblari."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from aiogram.types import Message

from bot.handlers import menu
from bot.keyboards.main import BTN_HELP, BTN_INVITE, BTN_RESULT, BTN_TEST, BTN_TODAY, main_menu_keyboard
from tests.helpers import complete_session, db_session, session_by_token

USER_ID = 880001


def _message(text: str = "") -> MagicMock:
    message = MagicMock(spec=Message)
    message.text = text
    message.answer = AsyncMock()
    message.from_user = SimpleNamespace(
        id=USER_ID, username="tester", first_name="Akbarali", last_name=None, language_code="uz", is_bot=False
    )
    return message


def _bind_session_to_user(client) -> str:
    token = complete_session(client)
    with db_session(client) as db:
        session_by_token(db, token).telegram_user_id = USER_ID
        db.commit()
    return token


def _patch_db(client, monkeypatch) -> None:
    monkeypatch.setattr("app.bot.handlers.SessionLocal", client.testing_session_factory)
    monkeypatch.setattr("bot.handlers.start.SessionLocal", client.testing_session_factory)


def test_menu_has_five_buttons_and_no_phone_request():
    rows = main_menu_keyboard().keyboard
    texts = [button.text for row in rows for button in row]
    assert texts == [BTN_TEST, BTN_TODAY, BTN_RESULT, BTN_INVITE, BTN_HELP]
    assert rows[0][0].web_app is not None
    assert not any(button.request_contact for row in rows for button in row)


def test_start_text_for_new_and_returning_user():
    new = menu.start_text("Akbarali", None)
    assert new.startswith("Assalomu alaykum, Akbarali!")
    assert "IQ test emas" in new and "24 ta" not in new
    back = menu.start_text("Akbarali", "ISTP")
    assert "Siz — «Usta» (ISTP)" in back and "Bugungi vaziyatlar" in back
    assert menu.start_text(None, None).startswith("Assalomu alaykum! 👋")


def test_start_command_greets_by_name_and_remembers_type(client, monkeypatch):
    from bot.handlers import start

    _patch_db(client, monkeypatch)
    message = _message("/start")
    asyncio.run(start.cmd_start(message, AsyncMock()))
    first = message.answer.await_args
    assert "Assalomu alaykum, Akbarali!" in first.args[0] and "IQ test emas" in first.args[0]
    assert first.kwargs["reply_markup"].keyboard[1][0].text == BTN_TODAY

    _bind_session_to_user(client)
    again = _message("/start")
    asyncio.run(start.cmd_start(again, AsyncMock()))
    assert "Siz — «" in again.answer.await_args.args[0]


def test_result_button_without_and_with_result(client, monkeypatch):
    _patch_db(client, monkeypatch)
    message = _message(BTN_RESULT)
    asyncio.run(menu.btn_result(message))
    assert message.answer.await_args.args[0] == menu.NO_RESULT_TEXT

    token = _bind_session_to_user(client)
    message = _message(BTN_RESULT)
    asyncio.run(menu.btn_result(message))
    markup = message.answer.await_args.kwargs["reply_markup"]
    assert "Sizning natijangiz" in message.answer.await_args.args[0]
    assert markup.inline_keyboard[0][0].url.endswith(f"/personality/result/{token}")


def test_result_link_is_never_given_for_someone_elses_session(client, monkeypatch):
    _patch_db(client, monkeypatch)
    complete_session(client)  # boshqa odamning natijasi, Telegramga bog'lanmagan
    message = _message(BTN_RESULT)
    asyncio.run(menu.btn_result(message))
    assert message.answer.await_args.args[0] == menu.NO_RESULT_TEXT


def test_invite_and_help_buttons(client, monkeypatch):
    _patch_db(client, monkeypatch)
    _bind_session_to_user(client)
    invite = _message(BTN_INVITE)
    asyncio.run(menu.btn_invite(invite))
    text = invite.answer.await_args.args[0]
    assert f"start=ref_{USER_ID}" in text and "Men «" in text

    help_message = _message(BTN_HELP)
    asyncio.run(menu.btn_help(help_message))
    assert "/bugun" in help_message.answer.await_args.args[0]


def test_today_button_opens_daily_situations_for_tested_user(client, monkeypatch):
    _patch_db(client, monkeypatch)
    _bind_session_to_user(client)
    message = _message(BTN_TODAY)
    asyncio.run(menu.btn_today(message))
    sent = [call.args[0] for call in message.answer.await_args_list]
    assert any("Bugungi vaziyat 1/3" in text for text in sent)


def test_menu_router_comes_before_catch_all_text_handler():
    # create_dispatcher() ni bu yerda chaqirmaymiz: routerlar bitta jarayonda faqat bir marta ulanadi.
    from pathlib import Path

    source = Path("bot/main.py").read_text(encoding="utf-8")
    assert source.index("include_router(menu_router)") < source.index("include_router(legacy_router)")
