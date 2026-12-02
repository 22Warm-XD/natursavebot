from __future__ import annotations

import re

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from telethon.errors import (
    ApiIdInvalidError,
    FloodWaitError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    PhoneNumberInvalidError,
    SessionPasswordNeededError,
)

from src.bot.states import LoginStates
from src.config import Settings
from src.db.repositories.settings import delete_telegram_credentials, save_telegram_credentials
from src.db.session import get_session
from src.userbot.client import UserbotManager


router = Router(name="login")


@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext, userbot: UserbotManager) -> None:
    await userbot.cancel_pending(message.from_user.id)
    await state.clear()
    await message.answer("Cancelled.")


@router.message(Command("logout"))
async def logout(message: Message, userbot: UserbotManager) -> None:
    await userbot.shutdown()
    async with get_session() as session:
        await delete_telegram_credentials(session)
        await session.commit()
    await message.answer("Legacy Telethon session removed from the local database.")


@router.message(Command("login"))
async def cmd_login(message: Message, state: FSMContext, settings: Settings) -> None:
    if settings.telegram_mode == "business":
        await message.answer(
            "The main mode is now Telegram Business, /login isn't needed.\n\n"
            "Connect it in Telegram: Settings -> Telegram Business -> Chatbots / Chat automation.\n"
            "Telethon login is available only with TELEGRAM_MODE=userbot or TELEGRAM_MODE=both."
        )
        return
    await state.set_state(LoginStates.api_id)
    await message.answer("Legacy userbot: enter the <code>api_id</code> from my.telegram.org.")


@router.message(LoginStates.api_id)
async def step_api_id(message: Message, state: FSMContext) -> None:
    try:
        api_id = int((message.text or "").strip())
    except ValueError:
        await message.answer("api_id must be a number. Try again or /cancel.")
        return
    await state.update_data(api_id=api_id)
    await state.set_state(LoginStates.api_hash)
    await message.answer("Now enter the <code>api_hash</code>. You can delete the message after sending.")


@router.message(LoginStates.api_hash)
async def step_api_hash(message: Message, state: FSMContext) -> None:
    api_hash = (message.text or "").strip()
    if not re.fullmatch(r"[a-fA-F0-9]{32}", api_hash):
        await message.answer("api_hash is usually 32 hex characters. Check the value or /cancel.")
        return
    await state.update_data(api_hash=api_hash)
    await state.set_state(LoginStates.phone)
    await message.answer("Enter the phone number in international format, e.g. <code>+79991234567</code>.")


@router.message(LoginStates.phone)
async def step_phone(message: Message, state: FSMContext, userbot: UserbotManager) -> None:
    data = await state.get_data()
    phone = (message.text or "").strip()
    pending = userbot.start_pending(message.from_user.id, data["api_id"], data["api_hash"])
    pending.phone = phone
    try:
        await pending.client.connect()
        sent = await pending.client.send_code_request(phone)
        pending.phone_code_hash = sent.phone_code_hash
    except PhoneNumberInvalidError:
        await message.answer("Telegram rejected the number. Start over with /login.")
        await state.clear()
        return
    except ApiIdInvalidError:
        await message.answer("api_id/api_hash are invalid. Start over with /login.")
        await state.clear()
        return
    except FloodWaitError as exc:
        await message.answer(f"FloodWait: wait {exc.seconds} seconds.")
        await state.clear()
        return
    await state.set_state(LoginStates.code)
    await message.answer("Code sent. Enter it in one message.")


@router.message(LoginStates.code)
async def step_code(message: Message, state: FSMContext, userbot: UserbotManager) -> None:
    pending = userbot.get_pending(message.from_user.id)
    if pending is None or not pending.phone:
        await message.answer("Login session lost. Run /login again.")
        await state.clear()
        return
    code = re.sub(r"\D", "", message.text or "")
    try:
        await pending.client.sign_in(pending.phone, code, phone_code_hash=pending.phone_code_hash)
    except SessionPasswordNeededError:
        await state.set_state(LoginStates.password)
        await message.answer("2FA password required. Enter the password in one message.")
        return
    except PhoneCodeInvalidError:
        await message.answer("Invalid code. Try again or /cancel.")
        return
    except PhoneCodeExpiredError:
        await message.answer("Code expired. Run /login again.")
        await state.clear()
        return
    await _finalize_login(message, state, userbot)


@router.message(LoginStates.password)
async def step_password(message: Message, state: FSMContext, userbot: UserbotManager) -> None:
    pending = userbot.get_pending(message.from_user.id)
    if pending is None:
        await message.answer("Login session lost. Run /login again.")
        await state.clear()
        return
    try:
        await pending.client.sign_in(password=message.text or "")
    except Exception:
        await message.answer("Couldn't sign in with that 2FA password. Try again or /cancel.")
        return
    await _finalize_login(message, state, userbot)


async def _finalize_login(message: Message, state: FSMContext, userbot: UserbotManager) -> None:
    pending = userbot.pop_pending(message.from_user.id)
    if pending is None:
        await message.answer("Couldn't complete login. Run /login again.")
        await state.clear()
        return
    session_string = pending.client.session.save()
    async with get_session() as session:
        await save_telegram_credentials(session, pending.api_id, pending.api_hash, session_string)
        await session.commit()
    await userbot.register_client(pending.client)
    await state.clear()
    await message.answer("Done. Legacy Telegram account connected, session saved encrypted.")
