from typing import Optional
import telegram.ext as tg
from telegram import Update
from pyrate_limiter import Duration, InMemoryBucket, Limiter, Rate

from RajniiRobot import (
    ALLOW_EXCL,
    DEV_USERS,
    RAJNI_PTB,
    SUDO_USERS,
    SUPPORT_USERS,
    TIGER_USERS,
    WHITELIST_USERS,
)
import RajniiRobot.modules.sql.blacklistusers_sql as sql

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

        Duration.CUSTOM = 15  # Custom duration: 15 seconds
        self.sec_limit = Rate(6, Duration.CUSTOM)  # 6 per 15 seconds
        self.min_limit = Rate(20, Duration.MINUTE)  # 20 per minute
        self.hour_limit = Rate(100, Duration.HOUR)  # 100 per hour
        self.daily_limit = Rate(1000, Duration.DAY)  # 1000 per day

        bucket = InMemoryBucket(
            [
                self.sec_limit,
                self.min_limit,
                self.hour_limit,
                self.daily_limit,
            ]
        )
        self.limiter = Limiter(bucket)

    @staticmethod
    def check_user(user: Optional[int]) -> bool:
        """Return True if user is to be ignored, else False."""
        if user is None:
            return False
        return bool(sql.is_user_blacklisted(user))


SpamChecker = AntiSpam()
MessageHandlerChecker = AntiSpam()


class CustomCommandHandler(tg.CommandHandler):
    def __init__(self, command, callback, **kwargs):
        kwargs.pop("admin_ok", None)
        super().__init__(command, callback, **kwargs)

    async def check_update(self, update: object):
        if not isinstance(update, Update) or not update.effective_message:
            return None

        message = update.effective_message
        user_id = update.effective_user.id if update.effective_user else None

        if message.text and len(message.text) > 1:
            fst_word = message.text.split(None, 1)[0]
            if len(fst_word) > 1 and any(
                fst_word.startswith(start) for start in CMD_STARTERS
            ):
                args = message.text.split()[1:]
                command_parts = fst_word[1:].split("@", 1)

                bot_username = RAJNI_PTB.bot.username
                if not bot_username:
                    me = await RAJNI_PTB.bot.get_me()
                    bot_username = me.username
                if not bot_username:
                    return None

                target_bot = (
                    command_parts[1].lower()
                    if len(command_parts) > 1
                    else bot_username.lower()
                )
                cmd_name = command_parts[0].lower()

                if (
                    frozenset({cmd_name}) not in self.commands
                    or target_bot != bot_username.lower()
                ):
                    return None

                if SpamChecker.check_user(user_id):
                    return None

                if self.filters:
                    filter_result = await self.filters.check_update(update)
                else:
                    filter_result = True

                if filter_result:
                    return args, filter_result
                return False
        return None

    def collect_additional_context(self, context, update, application, check_result):
        if isinstance(check_result, bool):
            context.args = update.effective_message.text.split()[1:]
        elif isinstance(check_result, (tuple, list)):
            context.args = check_result[0]
            if len(check_result) > 1 and isinstance(check_result[1], dict):
                context.user_data.update(check_result[1])
        else:
            context.args = []