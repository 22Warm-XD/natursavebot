from __future__ import annotations

import logging

from aiogram import Bot
from aiogram.types import BotCommand


logger = logging.getLogger(__name__)


COMMANDS = [
    BotCommand(command="start", description="connect Telegram Business"),
    BotCommand(command="business_status", description="Business connection status"),
    BotCommand(command="health", description="system check"),
    BotCommand(command="settings", description="settings"),
    BotCommand(command="savemode", description="enable or disable SAVE MODE"),
    BotCommand(command="savemode_settings", description="SAVE MODE settings"),
    BotCommand(command="deleted", description="deleted messages"),
    BotCommand(command="edits", description="message edits"),
    BotCommand(command="media", description="saved media"),
    BotCommand(command="search", description="search the local database"),
    BotCommand(command="chat", description="chat card"),
    BotCommand(command="summary", description="chat summary"),
    BotCommand(command="catchup", description="where you left off"),
    BotCommand(command="todos", description="tasks and promises"),
    BotCommand(command="remind", description="create a reminder"),
    BotCommand(command="digest", description="digests"),
    BotCommand(command="autoreply", description="auto-reply"),
    BotCommand(command="reply", description="reply draft"),
]


async def setup_bot_commands(bot: Bot) -> None:
    try:
        await bot.set_my_commands(COMMANDS)
    except Exception:
        logger.warning("failed to update bot command menu", exc_info=True)
