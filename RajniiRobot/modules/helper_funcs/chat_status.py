import contextlib
from functools import wraps
from threading import RLock
from time import perf_counter
from typing import Optional

from cachetools import TTLCache
from telegram import Chat, ChatMember, Update, User
from telegram.constants import ChatType, ParseMode
from telegram.error import TelegramError
from telegram.ext import CallbackContext

from RajniiRobot import (
    DEL_CMDS,
    DEV_USERS,
    OWNER_ID,
    RAJNI_PTB,
    SUDO_USERS,
    SUPPORT_CHAT,
    SUPPORT_USERS,
    TIGER_USERS,
    WHITELIST_USERS,
)
from RajniiRobot.modules.helper_funcs.admin_status import bot_is_admin

# Stores chat admins in memory for 10 minutes.
ADMIN_CACHE = TTLCache(maxsize=512, ttl=60 * 10, timer=perf_counter)
THREAD_LOCK = RLock()
anonymous_data = {}


async def can_delete(chat: Chat, bot_id: int) -> bool:
    member = await chat.get_member(bot_id)
    return bool(getattr(member, "can_delete_messages", False))


async def is_bot_admin(
    chat: Chat, bot_id: int, bot_member: Optional[ChatMember] = None
) -> bool:
    if chat.type == "private" or chat.all_members_are_administrators:
        return True
    if not bot_member:
        bot_member = await chat.get_member(bot_id)
    return bot_member.status in ("administrator", "creator")


async def is_anon(user: User, chat: Chat) -> bool:
    member = await chat.get_member(user.id)
    return bool(getattr(member, "is_anonymous", False))


def is_whitelist_plus(_: Chat, user_id: int) -> bool:
    return any(
        user_id in group
        for group in (
            WHITELIST_USERS,
            TIGER_USERS,
            SUPPORT_USERS,
            SUDO_USERS,
            DEV_USERS,
        )
    )


def is_support_plus(_: Chat, user_id: int) -> bool:
    return user_id in SUPPORT_USERS or user_id in SUDO_USERS or user_id in DEV_USERS


def is_sudo_plus(_: Chat, user_id: int) -> bool:
    return user_id in SUDO_USERS or user_id in DEV_USERS


async def user_can_changeinfo(chat: Chat, user: User, _: int) -> bool:
    member = await chat.get_member(user.id)
    return bool(getattr(member, "can_change_info", False))


def owner_plus(func):
    @wraps(func)
    async def is_owner_plus_func(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        user = update.effective_user
        msg = update.effective_message
        if user and user.id == OWNER_ID:
            return await func(update, context, *args, **kwargs)
        if not user or msg is None:
            return None
        if DEL_CMDS and msg.text and " " not in msg.text:
            with contextlib.suppress(TelegramError):
                await msg.delete()
        else:
            await msg.reply_text(
                "This is a restricted command.\nYou do not have permissions to run this."
            )
        return None

    return is_owner_plus_func


async def is_user_admin(
    update: Update, user_id: int, member: Optional[ChatMember] = None
) -> bool:
    chat = update.effective_chat
    msg = update.effective_message
    if chat is None:
        return False
    if (
        chat.type == "private"
        or user_id in SUDO_USERS
        or user_id in DEV_USERS
        or chat.all_members_are_administrators
        or (
            msg is not None
            and msg.reply_to_message is not None
            and msg.reply_to_message.sender_chat is not None
            and msg.reply_to_message.sender_chat.type != "channel"
        )
    ):
        return True

    if member is not None:
        return member.status in ("administrator", "creator")

    with THREAD_LOCK:
        cached = ADMIN_CACHE.get(chat.id)
    if cached is not None:
        return user_id in cached

    chat_admins = await RAJNI_PTB.bot.get_chat_administrators(chat.id)
    admin_list = [admin.user.id for admin in chat_admins]
    with THREAD_LOCK:
        ADMIN_CACHE[chat.id] = admin_list
    return user_id in admin_list


async def is_user_ban_protected(
    update: Update, user_id: int, member: Optional[ChatMember] = None
) -> bool:
    chat = update.effective_chat
    msg = update.effective_message
    if chat is None:
        return False
    if (
        chat.type == "private"
        or user_id in SUDO_USERS
        or user_id in DEV_USERS
        or user_id in WHITELIST_USERS
        or chat.all_members_are_administrators
        or (
            msg is not None
            and msg.reply_to_message is not None
            and msg.reply_to_message.sender_chat is not None
            and msg.reply_to_message.sender_chat.type != "channel"
        )
    ):
        return True
    if not member:
        member = await chat.get_member(user_id)
    return member.status in ("administrator", "creator")


def dev_plus(func):
    @wraps(func)
    async def is_dev_plus_func(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        user = update.effective_user
        msg = update.effective_message
        if user and user.id in DEV_USERS:
            return await func(update, context, *args, **kwargs)
        if not user or msg is None:
            return None
        if DEL_CMDS and msg.text and " " not in msg.text:
            with contextlib.suppress(TelegramError):
                await msg.delete()
        else:
            await msg.reply_text(
                "This is a developer restricted command.\nYou do not have permissions to run this."
            )
        return None

    return is_dev_plus_func


def sudo_plus(func):
    @wraps(func)
    async def is_sudo_plus_func(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        user = update.effective_user
        chat = update.effective_chat
        msg = update.effective_message
        if user and chat and is_sudo_plus(chat, user.id):
            return await func(update, context, *args, **kwargs)
        if not user or msg is None:
            return None
        if DEL_CMDS and msg.text and " " not in msg.text:
            with contextlib.suppress(TelegramError):
                await msg.delete()
        else:
            await msg.reply_text("At Least be an Admin to use these all Commands")
        return None

    return is_sudo_plus_func


def support_plus(func):
    @wraps(func)
    async def is_support_plus_func(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        user = update.effective_user
        chat = update.effective_chat
        msg = update.effective_message
        if user and chat and is_support_plus(chat, user.id):
            return await func(update, context, *args, **kwargs)
        if msg is not None and DEL_CMDS and msg.text and " " not in msg.text:
            with contextlib.suppress(TelegramError):
                await msg.delete()
        return None

    return is_support_plus_func


def whitelist_plus(func):
    @wraps(func)
    async def is_whitelist_plus_func(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        user = update.effective_user
        chat = update.effective_chat
        msg = update.effective_message
        if user and chat and is_whitelist_plus(chat, user.id):
            return await func(update, context, *args, **kwargs)
        if msg is not None:
            await msg.reply_text(
                f"You don't have access to use this.\nVisit @{SUPPORT_CHAT}"
            )
        return None

    return is_whitelist_plus_func


def user_admin(func):
    @wraps(func)
    async def is_admin(update: Update, context: CallbackContext, *args, **kwargs):
        user = update.effective_user
        msg = update.effective_message
        if user and await is_user_admin(update, user.id):
            return await func(update, context, *args, **kwargs)
        if not user or msg is None:
            return None
        if DEL_CMDS and msg.text and " " not in msg.text:
            with contextlib.suppress(TelegramError):
                await msg.delete()
        else:
            await msg.reply_text("Who dis non-admin telling me what to do?")
        return None

    return is_admin


def user_admin_no_reply(func):
    @wraps(func)
    async def is_not_admin_no_reply(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        user = update.effective_user
        msg = update.effective_message
        if user and await is_user_admin(update, user.id):
            return await func(update, context, *args, **kwargs)
        if not user or msg is None:
            return None
        if DEL_CMDS and msg.text and " " not in msg.text:
            with contextlib.suppress(TelegramError):
                await msg.delete()
        return None

    return is_not_admin_no_reply


def user_not_admin(func):
    @wraps(func)
    async def is_not_admin(update: Update, context: CallbackContext, *args, **kwargs):
        message = update.effective_message
        user = update.effective_user
        if message is None:
            return None
        if message.is_automatic_forward:
            return None
        if message.sender_chat and message.sender_chat.type != "channel":
            return None
        if user and not await is_user_admin(update, user.id):
            return await func(update, context, *args, **kwargs)
        return None

    return is_not_admin


def bot_admin(func):
    @wraps(func)
    async def is_admin(update: Update, context: CallbackContext, *args, **kwargs):
        chat = update.effective_chat
        msg = update.effective_message
        if chat is None or msg is None:
            return None
        update_chat_title = chat.title
        message_chat_title = msg.chat.title if msg.chat else None
        if update_chat_title == message_chat_title:
            not_admin = (
                "I'm not an admin in this chat, how about you promote me first?"
            )
        else:
            not_admin = (
                f"I'm not admin in <b>{update_chat_title}</b>, "
                "how about you promote me first?"
            )
        if await bot_is_admin(chat, context.bot.id):
            return await func(update, context, *args, **kwargs)
        await msg.reply_text(not_admin, parse_mode=ParseMode.HTML)
        return None

    return is_admin


def bot_can_delete(func):
    @wraps(func)
    async def delete_rights(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        bot = context.bot
        chat = update.effective_chat
        msg = update.effective_message
        if chat is None or msg is None:
            return None
        update_chat_title = chat.title
        message_chat_title = msg.chat.title if msg.chat else None
        if update_chat_title == message_chat_title:
            cant_delete = (
                "I can't delete messages here!\n"
                "Make sure I'm admin and can delete other user's messages."
            )
        else:
            cant_delete = (
                f"I can't delete messages in <b>{update_chat_title}</b>!\n"
                "Make sure I'm admin and can delete other user's messages there."
            )
        if await can_delete(chat, bot.id):
            return await func(update, context, *args, **kwargs)
        await msg.reply_text(cant_delete, parse_mode=ParseMode.HTML)
        return None

    return delete_rights


def can_promote(func):
    @wraps(func)
    async def promote_rights(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        chat = update.effective_chat
        msg = update.effective_message
        if chat is None or msg is None:
            return None
        update_chat_title = chat.title
        message_chat_title = msg.chat.title if msg.chat else None
        if update_chat_title == message_chat_title:
            cant_promote = (
                "I can't promote/demote people here!\n"
                "Make sure I'm admin and can appoint new admins."
            )
        else:
            cant_promote = (
                f"I can't promote/demote people in <b>{update_chat_title}</b>!\n"
                "Make sure I'm admin there and have the permission to appoint new admins."
            )
        bot_id = context.bot.id or 1241223850
        member = await chat.get_member(bot_id)
        if getattr(member, "can_promote_members", False):
            return await func(update, context, *args, **kwargs)
        await msg.reply_text(cant_promote, parse_mode=ParseMode.HTML)
        return None

    return promote_rights


def connection_status(func):
    @wraps(func)
    async def connected_status(
        update: Update, context: CallbackContext, *args, **kwargs
    ):
        if update.effective_chat is None or update.effective_user is None:
            return None
        msg = update.effective_message
        if conn := await connected(
            context.bot,
            update,
            update.effective_chat,
            update.effective_user.id,
            need_admin=False,
        ):
            chat = await RAJNI_PTB.bot.get_chat(conn)
            setattr(update, "_effective_chat", chat)
        elif msg is not None and msg.chat.type == ChatType.PRIVATE:
            await msg.reply_text(
                "Send /connect in a group that you and I have in common first."
            )
            return None
        return await func(update, context, *args, **kwargs)

    return connected_status


# Workaround for circular import with connection.py
from RajniiRobot.modules import connection

connected = connection.connected