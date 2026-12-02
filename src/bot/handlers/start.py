from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message


router = Router(name="start")


HELP_TEXT = """<b>Mnemora</b>
Telegram Business Save Mode & AI Assistant.

<b>How to connect</b>
1. Open Telegram.
2. Settings -> Telegram Business.
3. Chatbots / Chat automation.
4. Select this bot.
5. Grant message management rights and access to the personal chats you need.
6. Come back here and press /business_status.

<b>System</b>
/business_status - Telegram Business status
/health - system check
/settings - settings

<b>SAVE MODE</b>
/savemode on - enable SAVE MODE
/savemode off - disable SAVE MODE
/savemode_settings - settings
/deleted - deleted messages
/edits - message edits
/media - saved media
/search text - search
/chat name - chat card

<b>AI assistant</b>
/summary chat - summary
/catchup chat - where you left off
/todos - tasks and promises
/remind phrase - reminder
/digest now - digest
/autoreply on/off - auto-reply

<b>Replies</b>
/reply name | text - reply draft

<b>Dot commands</b>
.mute, .unmute, .info, .type, .repeat, .love
Work in Telegram Business mode in the same chat via business_connection_id.
The control bot in DM is needed for settings, logs and SAVE MODE notifications.

Sending on behalf of the Business account always goes through a draft and inline confirmation."""


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(HELP_TEXT)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)
