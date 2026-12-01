from enum import Enum
from time import perf_counter
from typing import Optional

from cachetools import TTLCache
from telegram import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    Update,
)
from telegram.constants import ParseMode

from RajniiRobot import DEV_USERS, SUDO_USERS, SUPPORT_USERS, WHITELIST_USERS

# Stores chat admins in memory for 30 minutes.
ADMINS_CACHE = TTLCache(maxsize=512, ttl=(60 * 30), timer=perf_counter)

# Stores bot admin status in memory for 10 minutes.
BOT_ADMIN_CACHE = TTLCache(maxsize=512, ttl=(60 * 10), timer=perf_counter)

SUDO_USERS = list(SUDO_USERS) + list(DEV_USERS)
WHITELIST_USERS = list(WHITELIST_USERS) + list(SUDO_USERS)
SUPPORT_USERS = list(SUPPORT_USERS) + list(SUDO_USERS)


class AdminPerms(Enum):
    CAN_RESTRICT_MEMBERS = "Can Restrict Members"
    CAN_PROMOTE_MEMBERS = "Can Promote Members"
    CAN_INVITE_USERS = "Can Invite Users"
    CAN_DELETE_MESSAGES = "Can Delete Messages"
    CAN_CHANGE_INFO = "Can Change Info"
    CAN_PIN_MESSAGES = "Can Pin Messages"
    IS_ANONYMOUS = "Is Anonymous"


class ChatStatus(Enum):
    CREATOR = "Creator"
    ADMIN = "Administrator"


def anon_reply_markup(cb_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="Prove identity",
                    callback_data=cb_id,
                )
            ]
        ]
    )


anon_reply_text = (
    "Seems like you're anonymous, click the button below to prove your identity"
)


async def edit_anon_msg(msg: Message, text: str):
    """Edit anon check message and remove the button."""
    await msg.edit_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=None)


async def user_is_not_admin_errmsg(
    msg: Optional[Message],
    permission: Optional[AdminPerms] = None,
    cb: Optional[CallbackQuery] = None,
):
    perm_label = permission.value if permission is not None else "Admin Rights"
    errmsg = f"You are missing the following rights to use this command:\n*{perm_label}*"
    if cb is not None:
        return await cb.answer(errmsg, show_alert=True)
    if msg is not None:
        return await msg.reply_text(errmsg, parse_mode=ParseMode.MARKDOWN)
    return None


async def button_expired_error(u: Update):
    errmsg = "This button has expired!"
    if u.callback_query is not None:
        await u.callback_query.answer(errmsg, show_alert=True)
        if u.effective_message is not None:
            await u.effective_message.delete()
        return None
    if u.effective_message is not None:
        return await u.effective_message.edit_text(
            errmsg, parse_mode=ParseMode.MARKDOWN
        )
    return None


anon_callbacks = {}