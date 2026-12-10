import asyncio
import html
import time
from datetime import datetime, timezone
from io import BytesIO

from telegram import Update
from telegram.constants import ChatMemberStatus, ChatType, ParseMode
from telegram.error import BadRequest, TelegramError
from telegram.ext import CallbackContext, CommandHandler, MessageHandler, filters
from telegram.helpers import mention_html

import RajniiRobot.modules.sql.global_bans_sql as sql
from RajniiRobot import (
    DEV_USERS,
    GLOBAL_LOGS,
    LOGGER,
    OWNER_ID,
    RAJNI_PTB,
    SUDO_USERS,
    SUPPORT_CHAT,
    SUPPORT_USERS,
    TIGER_USERS,
    WHITELIST_USERS,
)
from RajniiRobot.modules.helper_funcs.anonymous import user_admin
from RajniiRobot.modules.helper_funcs.chat_status import (
    bot_admin,
    is_user_admin,
    support_plus,
)
from RajniiRobot.modules.helper_funcs.extraction import (
    extract_user,
    extract_user_and_text,
)
from RajniiRobot.modules.helper_funcs.misc import send_to_list
from RajniiRobot.modules.sql.users_sql import get_user_com_chats

GBAN_ENFORCE_GROUP = 6

GBAN_ERRORS = {
    "User is an administrator of the chat",
    "Chat not found",
    "Not enough rights to restrict/unrestrict chat member",
    "User_not_participant",
    "Peer_id_invalid",
    "Group chat was deactivated",
    "Need to be inviter of a user to kick it from a basic group",
    "Chat_admin_required",
    "Only the creator of a basic group can kick group administrators",
    "Channel_private",
    "Not in the chat",
    "Can't remove chat owner",
}

UNGBAN_ERRORS = {
    "User is an administrator of the chat",
    "Chat not found",
    "Not enough rights to restrict/unrestrict chat member",
    "User_not_participant",
    "Method is available for supergroup and channel chats only",
    "Not in the chat",
    "Channel_private",
    "Chat_admin_required",
    "Peer_id_invalid",
    "User not found",
}

BANNED_STATUSES = {
    ChatMemberStatus.BANNED,
    "kicked",
    "banned",
}


async def _send_global_log(bot, text: str, parse_mode: str | None = ParseMode.HTML):
    if not GLOBAL_LOGS:
        await send_to_list(bot, SUDO_USERS + SUPPORT_USERS, text, html=(parse_mode == ParseMode.HTML))
        return None

    try:
        return await bot.send_message(GLOBAL_LOGS, text, parse_mode=parse_mode)
    except BadRequest:
        if parse_mode:
            try:
                return await bot.send_message(
                    GLOBAL_LOGS,
                    text + "\\n\\nFormatting has been disabled due to an unexpected error.",
                )
            except BadRequest as excp:
                LOGGER.warning("Failed to send log to GLOBAL_LOGS (%s): %s", GLOBAL_LOGS, excp)
        else:
            LOGGER.warning("Failed to send plain log to GLOBAL_LOGS (%s)", GLOBAL_LOGS)

    await send_to_list(bot, SUDO_USERS + SUPPORT_USERS, text, html=False)
    return None


@support_plus
async def gban(update: Update, context: CallbackContext) -> None:
    bot, args = context.bot, context.args
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat

    user_id, reason = await extract_user_and_text(message, args)

    if not user_id:
        await message.reply_text(
            "You don't seem to be referring to a user or the ID specified is incorrect..",
        )
        return

    if user_id in DEV_USERS:
        await message.reply_text("That user is a Destroyers")
        return

    if user_id in SUDO_USERS:
        await message.reply_text(
            "I spy, with my little eye... a Shadow Slayer! Why are you guys turning on each other?",
        )
        return

    if user_id in SUPPORT_USERS:
        await message.reply_text("OOOH someone's trying to gban a Guardian! *Grabs Popcorn*")
        return

    if user_id in TIGER_USERS:
        await message.reply_text("That's a Light Shooters! They cannot be banned!")
        return

    if user_id in WHITELIST_USERS:
        await message.reply_text("That's a Villain! They have a immune for ban and gban!")
        return

    if user_id == bot.id:
        await message.reply_text("You uhh...want me to punch myself?")
        return

    if user_id in [777000, 1087968824]:
        await message.reply_text("Fool! You can't attack Telegram's native tech!")
        return

    try:
        user_chat = await bot.get_chat(user_id)
    except BadRequest as excp:
        if excp.message == "User not found":
            await message.reply_text("I can't seem to find this user.")
            return
        raise

    if user_chat.type != ChatType.PRIVATE:
        await message.reply_text("That's not a user!")
        return

    if sql.is_user_gbanned(user_id):
        if not reason:
            await message.reply_text(
                "This user is already gbanned; I'd change the reason, but you haven't given me one...",
            )
            return

        if old_reason := sql.update_gban_reason(
            user_id,
            user_chat.username or user_chat.first_name,
            reason,
        ):
            await message.reply_text(
                f"This user is already gbanned, for the following reason:\\n<code>{html.escape(old_reason)}</code>\\nI've gone and updated it with your new reason!",
                parse_mode=ParseMode.HTML,
            )
        else:
            await message.reply_text(
                "This user is already gbanned, but had no reason set; I've gone and updated it!",
            )
        return

    await message.reply_text("On it!")

    start_time = time.time()
    datetime_fmt = "%Y-%m-%dT%H:%M"
    current_time = datetime.now(timezone.utc).strftime(datetime_fmt)

    if chat.type == ChatType.PRIVATE:
        chat_origin = f"<b>{html.escape(chat.title or chat.first_name or str(chat.id))} ({chat.id})</b>\\n"
    else:
        chat_origin = f"<b>{chat.id}</b>\\n"

    log_message = (
        f"#GBANNED\\n"
        f"<b>Originated from:</b> <code>{chat_origin}</code>\\n"
        f"<b>Admin:</b> {mention_html(user.id, user.first_name)}\\n"
        f"<b>Banned User:</b> {mention_html(user_chat.id, user_chat.first_name)}\\n"
        f"<b>Banned User ID:</b> <code>{user_chat.id}</code>\\n"
        f"<b>Event Stamp:</b> <code>{current_time}</code>"
    )

    if reason:
        if chat.type == ChatType.SUPERGROUP and chat.username:
            log_message += (
                f'\\n<b>Reason:</b> <a href="https://telegram.me/{chat.username}/{message.message_id}">'
                f"{html.escape(reason)}</a>"
            )
        else:
            log_message += f"\\n<b>Reason:</b> <code>{html.escape(reason)}</code>"

    log = await _send_global_log(bot, log_message, parse_mode=ParseMode.HTML)

    sql.gban_user(user_id, user_chat.username or user_chat.first_name, reason)

    chats = await get_user_com_chats(user_id) or []
    gbanned_chats = 0

    for target_chat in chats:
        chat_id = int(target_chat)
        if not sql.does_chat_gban(chat_id):
            continue

        try:
            await bot.ban_chat_member(chat_id, user_id)
            gbanned_chats += 1
        except BadRequest as excp:
            if excp.message not in GBAN_ERRORS:
                await message.reply_text(f"Could not gban due to: {excp.message}")
                await _send_global_log(
                    bot,
                    f"Could not gban due to {html.escape(excp.message)}",
                    parse_mode=ParseMode.HTML,
                )
                sql.ungban_user(user_id)
                return
        except TelegramError:
            pass

    if GLOBAL_LOGS and log is not None:
        try:
            await log.edit_text(
                f"{log_message}\\n<b>Chats affected:</b> <code>{gbanned_chats}</code>",
                parse_mode=ParseMode.HTML,
            )
        except BadRequest as excp:
            LOGGER.warning("Failed to edit gban log message: %s", excp)
    else:
        await send_to_list(
            bot,
            SUDO_USERS + SUPPORT_USERS,
            f"Gban complete! (User banned in <code>{gbanned_chats}</code> chats)",
            html=True,
        )

    end_time = time.time()
    gban_time = round((end_time - start_time), 2)
    if gban_time > 60:
        gban_time = round((gban_time / 60), 2)

    await message.reply_text("Done! Gbanned.", parse_mode=ParseMode.HTML)
    try:
        reason_text = html.escape(reason) if reason else "No reason specified"
        await bot.send_message(
            user_id,
            "#EVENT\\n"
            "You have been marked as Malicious and as such have been banned from any future groups we manage."
            f"\\n<b>Reason:</b> <code>{reason_text}</code>\\n"
            f"<b>Appeal Chat:</b> @{SUPPORT_CHAT}",
            parse_mode=ParseMode.HTML,
        )
    except TelegramError:
        pass


@support_plus
async def ungban(update: Update, context: CallbackContext) -> None:
    bot, args = context.bot, context.args
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat

    user_id = await extract_user(message, args)
    if not user_id:
        await message.reply_text(
            "You don't seem to be referring to a user or the ID specified is incorrect..",
        )
        return

    try:
        user_chat = await bot.get_chat(user_id)
    except BadRequest as excp:
        if excp.message == "User not found":
            await message.reply_text("I can't seem to find this user.")
            return
        raise

    if user_chat.type != ChatType.PRIVATE:
        await message.reply_text("That's not a user!")
        return

    if not sql.is_user_gbanned(user_id):
        await message.reply_text("This user is not gbanned!")
        return

    await message.reply_text(f"I'll give {user_chat.first_name} a second chance, globally.")

    start_time = time.time()
    datetime_fmt = "%Y-%m-%dT%H:%M"
    current_time = datetime.now(timezone.utc).strftime(datetime_fmt)

    if chat.type == ChatType.PRIVATE:
        chat_origin = f"<b>{html.escape(chat.title or chat.first_name or str(chat.id))} ({chat.id})</b>\\n"
    else:
        chat_origin = f"<b>{chat.id}</b>\\n"

    log_message = (
        f"#UNGBANNED\\n"
        f"<b>Originated from:</b> <code>{chat_origin}</code>\\n"
        f"<b>Admin:</b> {mention_html(user.id, user.first_name)}\\n"
        f"<b>Unbanned User:</b> {mention_html(user_chat.id, user_chat.first_name)}\\n"
        f"<b>Unbanned User ID:</b> <code>{user_chat.id}</code>\\n"
        f"<b>Event Stamp:</b> <code>{current_time}</code>"
    )

    log = await _send_global_log(bot, log_message, parse_mode=ParseMode.HTML)

    chats = await get_user_com_chats(user_id) or []
    ungbanned_chats = 0

    for target_chat in chats:
        chat_id = int(target_chat)
        if not sql.does_chat_gban(chat_id):
            continue

        try:
            member = await bot.get_chat_member(chat_id, user_id)
            if member.status in BANNED_STATUSES:
                await bot.unban_chat_member(chat_id, user_id)
                ungbanned_chats += 1
        except BadRequest as excp:
            if excp.message not in UNGBAN_ERRORS:
                await message.reply_text(f"Could not un-gban due to: {excp.message}")
                if GLOBAL_LOGS:
                    await _send_global_log(
                        bot,
                        f"Could not un-gban due to: {html.escape(excp.message)}",
                        parse_mode=ParseMode.HTML,
                    )
                else:
                    try:
                        await bot.send_message(OWNER_ID, f"Could not un-gban due to: {excp.message}")
                    except TelegramError as owner_excp:
                        LOGGER.warning("Failed to notify OWNER_ID of ungban error: %s", owner_excp)
                return
        except TelegramError:
            pass

    sql.ungban_user(user_id)

    if GLOBAL_LOGS and log is not None:
        try:
            await log.edit_text(
                f"{log_message}\\n<b>Chats affected:</b> {ungbanned_chats}",
                parse_mode=ParseMode.HTML,
            )
        except BadRequest as excp:
            LOGGER.warning("Failed to edit ungban log message: %s", excp)
    else:
        await send_to_list(bot, SUDO_USERS + SUPPORT_USERS, "un-gban complete!")

    end_time = time.time()
    ungban_time = round((end_time - start_time), 2)
    if ungban_time > 60:
        ungban_time = round((ungban_time / 60), 2)
        await message.reply_text(f"Person has been un-gbanned. Took {ungban_time} min")
    else:
        await message.reply_text(f"Person has been un-gbanned. Took {ungban_time} sec")


@support_plus
async def gbanlist(update: Update, context: CallbackContext) -> None:
    banned_users = sql.get_gban_list()

    if not banned_users:
        await update.effective_message.reply_text(
            "There aren't any gbanned users! You probably are a people pleaser...",
        )
        return

    banfile = "Screw these guys.\\n"
    for banned in banned_users:
        uid = banned.get("user_id", banned.get("_id"))
        banfile += f"• {banned.get('name')} - {uid}\\n"
        if banned.get("reason"):
            banfile += f"Reason: {banned['reason']}\\n"

    with BytesIO(banfile.encode("utf-8")) as output:
        output.name = "gbanlist.txt"
        await update.effective_message.reply_document(
            document=output,
            filename="gbanlist.txt",
            caption="Here is the list of currently gbanned users.",
        )


async def check_and_ban(update: Update, user_id: int, should_message: bool = True):
    if sql.is_user_gbanned(user_id):
        await update.effective_chat.ban_member(user_id)
        if should_message:
            text = (
                f"<b>Alert</b>: this user is globally banned.\\n"
                f"<code>*bans them from here*</code>.\\n"
                f"<b>Appeal chat</b>: @{SUPPORT_CHAT}\\n"
                f"<b>User ID</b>: <code>{user_id}</code>"
            )
            banned_user = sql.get_gbanned_user(user_id)
            reason = getattr(banned_user, "reason", None) or (
                banned_user.get("reason") if isinstance(banned_user, dict) else None
            )
            if reason:
                text += f"\\n<b>Ban Reason:</b> <code>{html.escape(reason)}</code>"
            await update.effective_message.reply_text(text, parse_mode=ParseMode.HTML)


@bot_admin
async def enforce_gban(update: Update, context: CallbackContext) -> None:
    if sql.does_chat_gban(update.effective_chat.id):
        user = update.effective_user
        msg = update.effective_message

        if user and not await is_user_admin(update, user.id):
            await check_and_ban(update, user.id)
            return

        if msg and msg.new_chat_members:
            for mem in msg.new_chat_members:
                await check_and_ban(update, mem.id)

        if msg and msg.reply_to_message and msg.reply_to_message.from_user:
            replied_user = msg.reply_to_message.from_user
            if not await is_user_admin(update, replied_user.id):
                await check_and_ban(update, replied_user.id, should_message=False)


@user_admin
async def gbanstat(update: Update, context: CallbackContext) -> None:
    args = context.args or []
    if args:
        if args[0].lower() in ["on", "yes"]:
            sql.enable_gbans(update.effective_chat.id)
            await update.effective_message.reply_text(
                "» Antispam is now enabled\\n"
                "I am now protecting your group from potential remote threats!",
            )
        elif args[0].lower() in ["off", "no"]:
            sql.disable_gbans(update.effective_chat.id)
            await update.effective_message.reply_text("» Antispan is now disabled")
    else:
        await update.effective_message.reply_text(
            f"Give me some arguments to choose a setting! on/off, yes/no!\\n\\n"
            f"Your current setting is: {sql.does_chat_gban(update.effective_chat.id)}\\n"
            f"When True, any gbans that happen will also happen in your group. "
            f"When False, they won't, leaving you at the possible mercy of spammers."
        )


async def clear_gbans(update: Update, context: CallbackContext):
    bot = context.bot
    banned = sql.get_gban_list() or []
    deleted = 0
    for item in banned:
        uid = item.get("user_id", item.get("_id"))
        await asyncio.sleep(0.1)
        try:
            acc = await bot.get_chat(uid)
            if not acc.first_name:
                deleted += 1
                sql.ungban_user(uid)
        except BadRequest:
            deleted += 1
            sql.ungban_user(uid)
    await update.effective_message.reply_text(
        f"Done! `{deleted}` deleted accounts were removed from the gbanlist.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def check_gbans(update: Update, context: CallbackContext):
    bot = context.bot
    banned = sql.get_gban_list() or []
    deleted = 0
    for item in banned:
        uid = item.get("user_id", item.get("_id"))
        await asyncio.sleep(0.1)
        try:
            acc = await bot.get_chat(uid)
            if not acc.first_name:
                deleted += 1
        except BadRequest:
            deleted += 1
    if deleted:
        await update.effective_message.reply_text(
            f"`{deleted}` deleted accounts found in the gbanlist! Run /cleangb to remove them from the database!",
            parse_mode=ParseMode.MARKDOWN,
        )
    else:
        await update.effective_message.reply_text("No deleted accounts in the gbanlist!")


def __stats__():
    return f"➛ {sql.num_gbanned_users()} gbanned users."


def __user_info__(user_id):
    is_gbanned = sql.is_user_gbanned(user_id)
    text = "Gbanned: <b>{}</b>"
    if user_id in [777000, 1087968824, 1241223850]:
        return ""
    if user_id in SUDO_USERS + TIGER_USERS + WHITELIST_USERS:
        return ""
    if is_gbanned:
        text = text.format("Yes")
        banned_user = sql.get_gbanned_user(user_id)
        reason = getattr(banned_user, "reason", None) or (
            banned_user.get("reason") if isinstance(banned_user, dict) else None
        )
        if reason:
            text += f"\\n<b>Reason:</b> <code>{html.escape(reason)}</code>"
        text += f"\\n<b>Appeal Chat:</b> @{SUPPORT_CHAT}"
    else:
        text = text.format("???")
    return text


def __migrate__(old_chat_id, new_chat_id):
    sql.migrate_chat(old_chat_id, new_chat_id)


def __chat_settings__(chat_id, user_id):
    return f"This chat is enforcing *gbans*: `{sql.does_chat_gban(chat_id)}`."


__help__ = f"""
*Admins only:*
➛ /antispam <on/off/yes/no>*:* Will toggle our antispam tech or return your current settings.

Anti-Spam, used by bot devs to ban spammers across all groups. This helps protect \\
you and your groups by removing spam flooders as quickly as possible.
*Note:* Users can appeal gbans or report spammers at @{SUPPORT_CHAT}
"""

RAJNI_PTB.add_handler(CommandHandler("gban", gban))
RAJNI_PTB.add_handler(CommandHandler("ungban", ungban))
RAJNI_PTB.add_handler(CommandHandler("gbanlist", gbanlist))
RAJNI_PTB.add_handler(CommandHandler("antispam", gbanstat, filters=filters.ChatType.GROUPS))
RAJNI_PTB.add_handler(CommandHandler("checkgb", check_gbans, filters=filters.User(OWNER_ID)))
RAJNI_PTB.add_handler(CommandHandler("cleangb", clear_gbans, filters=filters.User(OWNER_ID)))
RAJNI_PTB.add_handler(MessageHandler((filters.ALL & filters.ChatType.GROUPS), enforce_gban))

__mod_name__ = "Anti-Spam"