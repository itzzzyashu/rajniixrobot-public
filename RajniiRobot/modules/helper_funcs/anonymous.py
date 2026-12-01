from enum import Enum
import functools
from typing import Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import CallbackContext, CallbackQueryHandler

from RajniiRobot import DEV_USERS, RAJNI_PTB, SUDO_USERS


class AdminPerms(Enum):
    CAN_RESTRICT_MEMBERS = "can_restrict_members"
    CAN_PROMOTE_MEMBERS = "can_promote_members"
    CAN_INVITE_USERS = "can_invite_users"
    CAN_DELETE_MESSAGES = "can_delete_messages"
    CAN_CHANGE_INFO = "can_change_info"
    CAN_PIN_MESSAGES = "can_pin_messages"


class ChatStatus(Enum):
    OWNER = "creator"
    ADMINISTRATOR = "administrator"


anon_callbacks = {}
anon_callback_messages = {}


def user_admin(permission: Optional[AdminPerms] = None):
    def wrapper(func):
        @functools.wraps(func)
        async def awrapper(update: Update, context: CallbackContext, *args, **kwargs):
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
                    (update, context),
                    func,
                    args,
                    kwargs,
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
            has_perm = (
                mem.status == ChatStatus.OWNER.value
                or user_id in SUDO_USERS
                or (
                    mem.status in (ChatStatus.ADMINISTRATOR.value, ChatStatus.OWNER.value)
                    if permission is None
                    else bool(getattr(mem, permission.value, False))
                )
            )
            if has_perm:
                return await func(update, context, *args, **kwargs)

            perm_name = permission.name if permission is not None else "ADMIN"
            return await message.reply_text(
                f"You lack the permission: `{perm_name}`",
                parse_mode=ParseMode.MARKDOWN,
            )

        return awrapper

    return wrapper


async def anon_callback_handler1(upd: Update, _: CallbackContext):
    callback = upd.callback_query
    if callback is None or callback.data is None or upd.effective_chat is None:
        return None

    parts = callback.data.split("/")
    if len(parts) < 4:
        return None

    chat_id = int(parts[1])
    message_id = int(parts[2])
    perm = parts[3]

    try:
        mem = await upd.effective_chat.get_member(user_id=callback.from_user.id)
    except Exception as e:
        await callback.answer(f"Error: {e}", show_alert=True)
        return None

    if mem.status not in (ChatStatus.ADMINISTRATOR.value, ChatStatus.OWNER.value):
        await callback.answer("You aren't an admin.", show_alert=True)
        anon_msg_id = anon_callback_messages.pop((chat_id, message_id), None)
        if anon_msg_id is not None:
            await RAJNI_PTB.bot.delete_message(chat_id, anon_msg_id)
        await RAJNI_PTB.bot.send_message(
            chat_id, "You lack the permissions required for this command"
        )
        return None

    has_perm = (
        mem.status == ChatStatus.OWNER.value
        or mem.user.id in DEV_USERS
        or (perm == "None" or bool(getattr(mem, perm, False)))
    )
    if has_perm:
        cb = anon_callbacks.pop((chat_id, message_id), None)
        anon_msg_id = anon_callback_messages.pop((chat_id, message_id), None)
        if anon_msg_id is not None:
            await RAJNI_PTB.bot.delete_message(chat_id, anon_msg_id)
        if cb is not None:
            (orig_update, orig_context), target_func, args, kwargs = cb
            return await target_func(orig_update, orig_context, *args, **kwargs)
        return None

    await callback.answer("This isn't for you.", show_alert=True)
    return None


RAJNI_PTB.add_handler(CallbackQueryHandler(anon_callback_handler1, pattern=r"^anoncb/"))