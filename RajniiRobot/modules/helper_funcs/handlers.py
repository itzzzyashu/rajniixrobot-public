from typing import Optional

import telegram.ext as tg
from telegram import Update
from pyrate_limiter import Duration, InMemoryBucket, Limiter, Rate

from RajniiRobot import (
    ALLOW_EXCL,
    DEV_USERS,
    LOGGER,
    RAJNI_PTB,
    SUDO_USERS,
    SUPPORT_USERS,
    TIGER_USERS,
    WHITELIST_USERS,
)
import RajniiRobot.modules.sql.blacklistusers_sql as sql


# Used by other modules, including disable.py.
CMD_STARTERS = ("/", "?", ".", "~", "+") if ALLOW_EXCL else ("/", "?", ".", "+")


class AntiSpam:
    def __init__(self):
        self.whitelist = (
            (DEV_USERS or [])
            + (SUDO_USERS or [])
            + (WHITELIST_USERS or [])
            + (SUPPORT_USERS or [])
            + (TIGER_USERS or [])
        )

        Duration.CUSTOM = 15
        self.sec_limit = Rate(6, Duration.CUSTOM)
        self.min_limit = Rate(20, Duration.MINUTE)
        self.hour_limit = Rate(100, Duration.HOUR)
        self.daily_limit = Rate(1000, Duration.DAY)

        bucket = InMemoryBucket(
            [self.sec_limit, self.min_limit, self.hour_limit, self.daily_limit]
        )
        self.limiter = Limiter(bucket)

    @staticmethod
    def check_user(user: Optional[int]) -> bool:
        """Return True if the user is blacklisted and should be ignored."""
        if user is None:
            return False
        return bool(sql.is_user_blacklisted(user))


SpamChecker = AntiSpam()
MessageHandlerChecker = AntiSpam()


class CustomCommandHandler(tg.CommandHandler):
    """CommandHandler supporting the project's configured command prefixes."""

    def __init__(self, command, callback, **kwargs):
        # Keep compatibility with legacy modules passing this extra argument.
        kwargs.pop("admin_ok", None)
        super().__init__(command, callback, **kwargs)

    def check_update(self, update: object):
        """Match commands synchronously, as PTB expects."""
        if not isinstance(update, Update) or not update.effective_message:
            return None

        message = update.effective_message
        if not message.text:
            return None

        parts = message.text.split()
        if not parts:
            return None

        first_word = parts[0]
        if len(first_word) < 2 or not first_word.startswith(CMD_STARTERS):
            return None

        command_parts = first_word[1:].split("@", 1)
        command_name = command_parts[0].lower()

        if not command_name or command_name not in self.commands:
            return None

        chat = update.effective_chat
        user = update.effective_user
        user_id = user.id if user else None
        LOGGER.info(
            "[DBG handlers] cmd=%r raw_parts=%s chat_id=%s chat_type=%s user_id=%s self_cmds=%s",
            command_name,
            command_parts,
            getattr(chat, "id", None),
            getattr(chat, "type", None),
            user_id,
            sorted(self.commands),
        )

        # Never make an async/network request while PTB is checking handlers.
        # Explicit @botname addressing is accepted only when our username is known.
        if len(command_parts) == 2:
            bot_username = getattr(RAJNI_PTB.bot, "username", None)
            if not bot_username or command_parts[1].lower() != bot_username.lower():
                LOGGER.warning(
                    "[DBG handlers] cmd=%r mention mismatch: target=%r bot_username=%r -> None",
                    command_name,
                    command_parts[1],
                    bot_username,
                )
                return None

        if SpamChecker.check_user(user_id):
            LOGGER.warning(
                "[DBG handlers] cmd=%r blocked by SpamChecker.check_user(%s) -> None",
                command_name,
                user_id,
            )
            return None

        filter_result = self.filters.check_update(update) if self.filters else True
        LOGGER.info(
            "[DBG handlers] cmd=%r filter_result=%r",
            command_name,
            filter_result,
        )
        if not filter_result:
            LOGGER.warning(
                "[DBG handlers] cmd=%r filter_result falsy -> False",
                command_name,
            )
            return False

        LOGGER.info("[DBG handlers] cmd=%r MATCHED; returning args=%s", command_name, parts[1:])
        return parts[1:], filter_result

    def collect_additional_context(self, context, update, application, check_result):
        if isinstance(check_result, bool):
            message = update.effective_message
            context.args = message.text.split()[1:] if message and message.text else []
        elif isinstance(check_result, (tuple, list)):
            context.args = check_result[0]
            if len(check_result) > 1 and isinstance(check_result[1], dict):
                context.user_data.update(check_result[1])
        else:
            context.args = []
        LOGGER.info(
            "[DBG handlers] collect_additional_context check_result_type=%s args=%s",
            type(check_result).__name__,
            context.args,
        )