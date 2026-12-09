from typing import Optional
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import CallbackContext, CommandHandler, filters
from telegram.helpers import escape_markdown

from RajniiRobot import RAJNI_PTB
from RajniiRobot.modules.helper_funcs.admin_status import (
    AdminPerms,
    user_admin_check,
)
from RajniiRobot.modules.helper_funcs.string_handling import markdown_parser
import RajniiRobot.modules.sql.rules_sql as sql


async def get_rules(update: Update, context: CallbackContext):
    chat_id = update.effective_chat.id
    await send_rules(update, chat_id)


async def send_rules(update: Update, chat_id: int, from_pm: bool = False):
    bot = RAJNI_PTB.bot
    user = update.effective_user
    message = update.effective_message
    try:
        chat = await bot.get_chat(chat_id)
    except BadRequest as excp:
        if excp.message != "Chat not found" or not from_pm:
            raise

        if user:
            await bot.send_message(
                user.id,
                "The rules shortcut for this chat hasn't been set properly! Ask admins to "
                "fix this.\nMaybe they forgot the hyphen in ID",
            )
        return

    rules = await sql.get_rules(chat_id)
    text = f"The rules for *{escape_markdown(chat.title)}* are:\n\n{rules}"

    if from_pm and rules and user:
        await bot.send_message(
            user.id,
            text,
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    elif from_pm and user:
        await bot.send_message(
            user.id,
            "The group admins haven't set any rules for this chat yet. "
            "This probably doesn't mean it's lawless though...!",
        )
    elif rules:
        btn = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                text="Rules",
                url=f"t.me/{bot.username}?start={chat_id}",
            )
        ]])
        txt = "Please click the button below to see the rules."
        if message.reply_to_message:
            await message.reply_to_message.reply_text(txt, reply_markup=btn)
        else:
            await message.reply_text(txt, reply_markup=btn)
    else:
        await message.reply_text(
            "The group admins haven't set any rules for this chat yet. "
            "This probably doesn't mean it's lawless though...!"
        )


@user_admin_check(AdminPerms.CAN_CHANGE_INFO)
async def set_rules(update: Update, context: CallbackContext):
    chat_id = update.effective_chat.id
    msg = update.effective_message

    raw_text = msg.text or ""
    args = raw_text.split(None, 1)
    if len(args) == 2:
        txt = args[1]
        offset = len(txt) - len(raw_text)
        markdown_rules = markdown_parser(
            txt,
            entities=msg.parse_entities(),
            offset=offset,
        )

        sql.set_rules(chat_id, markdown_rules)
        await msg.reply_text("Successfully set rules for this group.")


@user_admin_check(AdminPerms.CAN_CHANGE_INFO)
async def clear_rules(update: Update, context: CallbackContext):
    chat_id = update.effective_chat.id
    chat = update.effective_chat

    await sql.set_rules(chat_id, "")
    await update.effective_message.reply_text(
        f"Rules for {chat.title} were successfully cleared!"
    )


def __stats__():
    return f"➛ {sql.num_chats()} chats have rules set."


def __import_data__(chat_id, data):
    rules = data.get("info", {}).get("rules", "")
    sql.set_rules(chat_id, rules)


def __migrate__(old_chat_id, new_chat_id):
    sql.migrate_chat(old_chat_id, new_chat_id)


def __chat_settings__(chat_id):
    return f"This chat has had it's rules set: `{bool(sql.get_rules(chat_id))}`"


__mod_name__ = "Rules"

RAJNI_PTB.add_handler(CommandHandler("rules", get_rules, filters=filters.ChatType.GROUPS))
RAJNI_PTB.add_handler(CommandHandler("setrules", set_rules, filters=filters.ChatType.GROUPS))
RAJNI_PTB.add_handler(CommandHandler("clearrules", clear_rules, filters=filters.ChatType.GROUPS))