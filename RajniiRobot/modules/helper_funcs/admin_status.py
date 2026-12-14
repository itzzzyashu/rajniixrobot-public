from functools import wraps
from threading import RLock
from typing import Optional

from telegram import (
    Chat,
    ChatMember,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.ext import CallbackContext as Ctx
from telegram.ext import CallbackQueryHandler as CBHandler

from RajniiRobot import RAJNI_PTB
from .admin_status_helpers import (
    ADMINS_CACHE as A_CACHE,
    BOT_ADMIN_CACHE as B_CACHE,
    SUDO_USERS,
    AdminPerms,
    button_expired_error as bxp,
    edit_anon_msg as eam,
)

anon_callbacks = {}
anon_callback_messages = {}
RLOCK = RLock()


def _has_permission(member: ChatMember, permission: Optional[AdminPerms]) -> bool:
    if member.status == "creator":
        return True
    if permission is None:
        return member.status in ("administrator", "creator")
    attr_name = permission.value if isinstance(permission, AdminPerms) else str(permission)
    return bool(getattr(member, attr_name, False))


async def bot_is_admin(
    chat: Chat, bot_id: int, bot_member: Optional[ChatMember] = None
) -> bool:
    if chat.type == "private" or chat.all_members_are_administrators:
        return True
    if not bot_member:
        bot_member = await chat.get_member(bot_id)
    return bot_member.status in ("administrator", "creator")


# Decorator factory:
# @bot_admin_check() to check admin status only
# @bot_admin_check(AdminPerms.CAN_...) to check a specific permission
def bot_admin_check(permission: Optional[AdminPerms] = None):
    def wrapper(func):
        @wraps(func)
        async def wrapped(update: Update, context: Ctx, *args, **kwargs):
            chat = update.effective_chat
            message = update.effective_message
            if chat is None:
                return None
            if chat.type == "private" or chat.all_members_are_administrators:
                return await func(update, context, *args, **kwargs)

            bot_id = context.bot.id or 1241223850
            bot_member = B_CACHE.get(chat.id)
            if bot_member is None:
                bot_member = await context.bot.get_chat_member(chat.id, bot_id)
                B_CACHE[chat.id] = bot_member

            if permission is not None:
                if bool(getattr(bot_member, permission.value, False)):
                    return await func(update, context, *args, **kwargs)
                if message:
                    perm_text = (
                        permission.name.lower()
                        .replace("is_", "am ")
                        .replace("_", " ")
                    )
                    return await message.reply_text(
                        f"I can't perform this action due to missing permissions;\n"
                        f"Make sure I am an admin and {perm_text}!"
                    )
                return None

            if bot_member.status in ("administrator", "creator"):
                return await func(update, context, *args, **kwargs)
            if message:
                return await message.reply_text(
                    "I can't perform this action because I'm not admin!"
                )
            return None

        return wrapped

    return wrapper


def user_is_admin(
    update: Update,
    user_id: int,
    channels: bool = False,
    allow_moderators: bool = False,
    perm: Optional[AdminPerms] = None,
    member: Optional[ChatMember] = None,
) -> bool:
    chat = update.effective_chat
    message = update.effective_message
    if chat is None:
        return False
    if chat.type == "private" or user_id in SUDO_USERS:
        return True
    if (
        channels
        and message is not None
        and message.sender_chat is not None
        and message.sender_chat.type != "channel"
    ):
        return True

    if member is None:
        cached_admins = A_CACHE.get(chat.id, [])
        for admin in cached_admins:
            if admin.user.id == user_id:
                member = admin
                break

    if member is None:
        return False

    if perm is not None:
        try:
            the_perm = perm.value if isinstance(perm, AdminPerms) else perm
        except AttributeError:
            bxp(update)
            return False
        return member.status == "creator" or bool(getattr(member, the_perm, False))

    return member.status in ("administrator", "creator")


async def get_mem_from_cache(user_id: int, chat_id: int) -> Optional[ChatMember]:
    with RLOCK:
        cached_admins = A_CACHE.get(chat_id)
        if cached_admins is not None:
            for admin in cached_admins:
                if admin.user.id == user_id:
                    return admin
            return None

    admins = await RAJNI_PTB.bot.get_chat_administrators(chat_id)
    with RLOCK:
        A_CACHE[chat_id] = admins
    for admin in admins:
        if admin.user.id == user_id:
            return admin
    return None


def user_admin_check(permission: Optional[AdminPerms] = None):
    def wrapper(func):
        @wraps(func)
        async def awrapper(update: Update, context: Ctx, *args, **kwargs):
            chat = update.effective_chat
            message = update.effective_message
            if chat is None or message is None:
                return None
            if chat.type == "private":
                return await func(update, context, *args, **kwargs)

            perm_value = permission.value if permission is not None else "None"

            if message.sender_chat is not None:
                callback_id = f"anoncb/{message.chat.id}/{message.message_id}/{perm_value}"
                anon_callbacks[(message.chat.id, message.message_id)] = (
                    update,
                    context,
                    func,
                    args,
                    kwargs,
                    message,
                )
                reply_msg = await message.reply_text(
                    "Seems like you're anonymous, click the button below to prove your identity",
                    reply_markup=InlineKeyboardMarkup(
                        [
                            [
                                InlineKeyboardButton(
                                    text="Prove identity",
                                    callback_data=callback_id,
                                )
                            ]
                        ]
                    ),
                )
                anon_callback_messages[(message.chat.id, message.message_id)] = (
                    reply_msg.message_id
                )
                return None

            if message.from_user is None:
                return None

            user_id = message.from_user.id
            chat_id = message.chat.id
            mem = await context.bot.get_chat_member(chat_id=chat_id, user_id=user_id)
            if user_id in SUDO_USERS or _has_permission(mem, permission):
                return await func(update, context, *args, **kwargs)

            missing_perm = permission.name if permission is not None else "ADMIN"
            return await message.reply_text(
                f"You lack the permission: `{missing_perm}`",
                parse_mode=ParseMode.MARKDOWN,
            )

        return awrapper

    return wrapper


# Decorator, can be used as @user_not_admin_check to check user is not admin
def user_not_admin_check(func):
    @wraps(func)
    async def wrapped(update: Update, context: Ctx, *args, **kwargs):
        message = update.effective_message
        if message is None:
            return None
        user = message.sender_chat or update.effective_user
        if (
            message.is_automatic_forward
            or (message.sender_chat and message.sender_chat.type != "channel")
            or not user
        ):
            return None
        if not await user_is_admin(update, user.id, channels=True):
            return await func(update, context, *args, **kwargs)
        return None

    return wrapped


async def perm_callback_check(upd: Update, _: Ctx):
    callback = upd.callback_query
    if callback is None or callback.data is None:
        return None

    parts = callback.data.split("/")
    if len(parts) < 4:
        return None

    chat_id = int(parts[1])
    message_id = int(parts[2])
    perm = parts[3]
    user_id = callback.from_user.id
    msg = upd.effective_message

    mem = await get_mem_from_cache(user_id, chat_id)
    has_perm = user_id in SUDO_USERS or (
        mem is not None
        and (
            mem.status == "creator"
            if perm == "None"
            else bool(getattr(mem, perm, False))
        )
    )

    if not has_perm:
        if msg is not None:
            await eam(
                msg,
                "You need to be an admin to perform this action!"
                if perm == "None"
                else f"You lack the permission: `{perm}`!",
            )
        return None

    cb_entry = anon_callbacks.pop((chat_id, message_id), None)
    anon_callback_messages.pop((chat_id, message_id), None)
    if cb_entry is None:
        if msg is not None:
            await eam(msg, "This message is no longer valid.")
            await msg.delete()
        return None

    orig_update, orig_context, target_func, args, kwargs, orig_message = cb_entry
    setattr(orig_update, "_effective_user", upd.effective_user)
    setattr(orig_update, "_effective_message", orig_message)
    return await target_func(orig_update, orig_context, *args, **kwargs)


RAJNI_PTB.add_handler(CBHandler(perm_callback_check, pattern=r"^anoncb/"))