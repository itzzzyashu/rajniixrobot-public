import contextlib
from asyncio import sleep
from io import BytesIO

from telegram import InlineKeyboardButton, MessageOriginUser, Update
from telegram.error import BadRequest, TelegramError
from telegram.ext import CallbackContext, CommandHandler, MessageHandler, filters

import RajniiRobot.modules.sql.users_sql as sql
from RajniiRobot import LOGGER, RAJNI_PTB

USERS_GROUP = 4
CHAT_GROUP = 10


async def get_user_id(username):
    if len(username) <= 5:
        return None

    if username.startswith("@"):
        username = username[1:]

    users = sql.get_userid_by_name(username)
    if not users:
        return None

    if len(users) == 1:
        return users[0]["_id"]

    for user_obj in users:
        try:
            userdat = await RAJNI_PTB.bot.get_chat(user_obj["_id"])
            if userdat.username == username:
                return userdat.id
        except BadRequest as excp:
            if excp.message != "Chat not found":
                LOGGER.exception("Error extracting user ID")

    return None


async def broadcast(update: Update, context: CallbackContext) -> None:
    msg = update.effective_message
    if not msg or not msg.text:
        return
    to_send = msg.text.split(None, 1)
    if len(to_send) >= 2:
        chats_ = sql.get_all_chats() or []
        failed = 0
        for chat in chats_:
            try:
                await context.bot.send_message(int(chat["chat_id"]), to_send[1])
                await sleep(0.1)
            except TelegramError:
                failed += 1
                LOGGER.warning(
                    "Couldn't send broadcast to %s, group name %s",
                    str(chat["chat_id"]),
                    str(chat.get("chat_name", "")),
                )

        await msg.reply_text(
            f"Broadcast complete. {failed} groups failed to receive the message, probably due to being kicked."
        )


async def log_user(update: Update, _: CallbackContext):
    chat = update.effective_chat
    msg = update.effective_message

    if msg and msg.from_user and chat:
        sql.update_user(msg.from_user.id, msg.from_user.username, chat.id, chat.title)

    if msg and (rep := msg.reply_to_message):
        if rep.from_user and chat:
            sql.update_user(
                rep.from_user.id,
                rep.from_user.username,
                chat.id,
                chat.title,
            )

        if isinstance(rep.forward_origin, MessageOriginUser):
            fwd_user = rep.forward_origin.sender_user
            sql.update_user(
                fwd_user.id,
                fwd_user.username,
            )

        if rep.entities:
            for entity in rep.entities:
                if entity.type in ["text_mention", "mention"]:
                    with contextlib.suppress(AttributeError):
                        sql.update_user(entity.user.id, entity.user.username)
        if rep.sender_chat and not rep.is_automatic_forward and chat:
            sql.update_user(
                rep.sender_chat.id,
                rep.sender_chat.username,
                chat.id,
                chat.title,
            )

    if msg and msg.forward_origin and isinstance(msg.forward_origin, MessageOriginUser):
        user = msg.forward_origin.sender_user
        sql.update_user(user.id, user.username)

    if msg and msg.entities:
        for entity in msg.entities:
            if entity.type in ["text_mention", "mention"]:
                with contextlib.suppress(AttributeError):
                    sql.update_user(entity.user.id, entity.user.username)

    if msg and msg.sender_chat and not msg.is_automatic_forward and chat:
        sql.update_user(
            msg.sender_chat.id, msg.sender_chat.username, chat.id, chat.title
        )

    if msg and msg.new_chat_members and chat:
        for user in msg.new_chat_members:
            if msg.from_user and user.id == msg.from_user.id:
                continue
            sql.update_user(user.id, user.username, chat.id, chat.title)


async def chats(update: Update, context: CallbackContext) -> None:
    all_chats = sql.get_all_chats() or []
    chatfile = "List of chats.\n0. Chat name | Chat ID | Members count\n"
    idx = 1
    for chat in all_chats:
        chat_id = chat["chat_id"] if isinstance(chat, dict) else chat.chat_id
        chat_name = chat.get("chat_name") if isinstance(chat, dict) else chat.chat_name
        with contextlib.suppress(Exception):
            chat_members = await context.bot.get_chat_member_count(chat_id)
            chatfile += f"{idx}. {chat_name} | {chat_id} | {chat_members}\n"
            idx += 1
    with BytesIO(chatfile.encode("utf-8")) as output:
        output.name = "glist.txt"
        await update.effective_message.reply_document(
            document=output,
            filename="glist.txt",
            caption="Here be the list of groups in my database.",
        )


def build_keyboard_alternate(buttons):
    keyb = []
    for btn in buttons:
        if btn[2] and keyb:
            keyb[-1].append(InlineKeyboardButton(btn[0], url=btn[1]))
        else:
            keyb.append([InlineKeyboardButton(btn[0], url=btn[1])])

    return keyb


def __user_info__(user_id):
    if user_id in [777000, 1087968824, 1241223850]:
        return """╘═━「 Groups count: <code>???</code> 」"""
    num_chats = sql.get_user_num_chats(user_id)
    return f"""╘═━「 Groups count: <code>{num_chats}</code> 」"""


def __stats__():
    return f"➛ {sql.num_users()} users, across {sql.num_chats()} chats"


def __migrate__(old_chat_id, new_chat_id):
    sql.migrate_chat(old_chat_id, new_chat_id)


RAJNI_PTB.add_handler(
    CommandHandler(["broadcastall", "broadcastusers", "broadcastgroups"], broadcast)
)
RAJNI_PTB.add_handler(MessageHandler(filters.ALL & filters.ChatType.GROUPS, log_user))
RAJNI_PTB.add_handler(CommandHandler("groups", chats))

__mod_name__ = "Users"