from datetime import datetime, timezone
from functools import wraps
import inspect
from telegram.constants import ChatType, ParseMode
from telegram import (
    MessageOriginChannel,
    MessageOriginChat,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    Update,
)
from telegram.error import BadRequest, Forbidden
from telegram.ext import CallbackContext, CallbackQueryHandler, CommandHandler
from telegram.helpers import escape_markdown

from RajniiRobot import GLOBAL_LOGS, LOGGER, RAJNI_PTB
from RajniiRobot.modules.helper_funcs.anonymous import AdminPerms, user_admin
from RajniiRobot.modules.helper_funcs.chat_status import (
    is_user_admin,
    user_admin as u_admin,
)
from RajniiRobot.modules.helper_funcs.misc import is_module_loaded
from RajniiRobot.modules.sql import log_channel_sql as sql

FILENAME = __name__.rsplit(".", 1)[-1]


async def _resolve_result(func, *args, **kwargs):
    res = func(*args, **kwargs)
    if inspect.isawaitable(res):
        return await res
    return res


if is_module_loaded(FILENAME):

    def loggable(func):

        @wraps(func)
        async def log_action(update: Update, context: CallbackContext, *args, **kwargs):
            result = await _resolve_result(func, update, context, *args, **kwargs)
            chat = update.effective_chat
            message = update.effective_message
            if result:
                if chat and chat.type == ChatType.SUPERGROUP and chat.username and message:
                    result += (
                        f"\n<b>Link:</b> "
                        f"<a href='https://t.me/{chat.username}/{message.message_id}'>click here</a>"
                    )
                if chat and (log_chat := sql.get_chat_log_channel(chat.id)):
                    try:
                        await send_log(context, log_chat, chat.id, result)
                    except AttributeError:
                        sql.stop_chat_logging(chat.id)
            elif result != "":
                LOGGER.warning(
                    "%s was set as loggable, but had no return statement.",
                    func,
                )

            return result

        return log_action

    def gloggable(func):

        @wraps(func)
        async def glog_action(update: Update, context: CallbackContext, *args, **kwargs):
            result = await _resolve_result(func, update, context, *args, **kwargs)
            chat = update.effective_chat
            message = update.effective_message

            if result:
                datetime_fmt = "%H:%M - %d-%m-%Y"
                now_utc = datetime.now(timezone.utc).strftime(datetime_fmt)
                result += f"\n<b>Event Stamp</b>: <code>{now_utc}</code>"

                if message and message.chat.type == ChatType.SUPERGROUP and chat and chat.username:
                    result += (
                        f"\n<b>Link:</b> "
                        f"<a href='https://t.me/{chat.username}/{message.message_id}'>click here</a>"
                    )
                if GLOBAL_LOGS and chat:
                    await send_log(context, str(GLOBAL_LOGS), chat.id, result)

            return result

        return glog_action

    async def send_log(
        context: CallbackContext,
        log_chat_id: str | int,
        orig_chat_id: str | int,
        result: str,
    ):
        bot = context.bot
        try:
            await bot.send_message(
                log_chat_id,
                result,
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
        except BadRequest as excp:
            if excp.message == "Chat not found":
                await bot.send_message(
                    orig_chat_id,
                    "This log channel has been deleted - unsetting.",
                )
                sql.stop_chat_logging(orig_chat_id)
            else:
                LOGGER.warning(excp.message)
                LOGGER.warning(result)
                LOGGER.exception("Could not parse")

                await bot.send_message(
                    log_chat_id,
                    result
                    + "\n\nFormatting has been disabled due to an unexpected error.",
                )

    @u_admin
    async def logging(update: Update, context: CallbackContext) -> None:
        bot = context.bot
        message = update.effective_message
        chat = update.effective_chat

        if log_channel := sql.get_chat_log_channel(chat.id):
            log_channel_info = await bot.get_chat(log_channel)
            await message.reply_text(
                f"This group has all its logs sent to:"
                f" {escape_markdown(log_channel_info.title)} (`{log_channel}`)",
                parse_mode=ParseMode.MARKDOWN,
            )
        else:
            await message.reply_text("No log channel has been set for this group!")

    @user_admin(AdminPerms.CAN_CHANGE_INFO)
    async def setlog(update: Update, context: CallbackContext) -> None:
        bot = context.bot
        message = update.effective_message
        chat = update.effective_chat

        if chat.type == ChatType.CHANNEL:
            await message.reply_text(
                "Now, forward the /setlog to the group you want to tie this channel to!"
            )
        elif isinstance(message.forward_origin, (MessageOriginChannel, MessageOriginChat)):
            fwd_chat = message.forward_origin.chat if isinstance(message.forward_origin, MessageOriginChannel) else message.forward_origin.sender_chat
            sql.set_chat_log_channel(chat.id, fwd_chat.id)
            try:
                await message.delete()
            except BadRequest as excp:
                if excp.message != "Message to delete not found":
                    LOGGER.exception(
                        "Error deleting message in log channel. Should work anyway though."
                    )

            try:
                await bot.send_message(
                    fwd_chat.id,
                    f"This channel has been set as the log channel for {chat.title or chat.first_name}.",
                )
            except Forbidden as excp:
                if excp.message == "Forbidden: bot is not a member of the channel chat":
                    await bot.send_message(chat.id, "Successfully set log channel!")
                else:
                    LOGGER.exception("ERROR in setting the log channel.")

            await bot.send_message(chat.id, "Successfully set log channel!")
        else:
            await message.reply_text(
                "The steps to set a log channel are:\n"
                " - add bot to the desired channel\n"
                " - send /setlog to the channel\n"
                " - forward the /setlog to the group\n"
            )

    @user_admin(AdminPerms.CAN_CHANGE_INFO)
    async def unsetlog(update: Update, context: CallbackContext) -> None:
        bot = context.bot
        message = update.effective_message
        chat = update.effective_chat

        if log_channel := sql.stop_chat_logging(chat.id):
            await bot.send_message(
                log_channel, f"Channel has been unlinked from {chat.title}"
            )
            await message.reply_text("Log channel has been un-set.")
        else:
            await message.reply_text("No log channel has been set yet!")

    def __stats__():
        return f"➛ {sql.num_logchannels()} log channels set."

    def __migrate__(old_chat_id, new_chat_id):
        sql.migrate_chat(old_chat_id, new_chat_id)

    async def __chat_settings__(chat_id, user_id):
        if log_channel := sql.get_chat_log_channel(chat_id):
            log_channel_info = await RAJNI_PTB.bot.get_chat(log_channel)
            return (
                f"This group has all its logs sent to: "
                f"{escape_markdown(log_channel_info.title)} (`{log_channel}`)"
            )
        return "No log channel is set for this group!"

    __help__ = """
*Admins only:*
- `/logchannel`*:* get log channel info
- `/setlog`*:* set the log channel.
- `/unsetlog`*:* unset the log channel.
Setting the log channel is done by:
- adding the bot to the desired channel (as an admin!)
- sending `/setlog` in the channel
- forwarding the `/setlog` to the group
"""

    __mod_name__ = "Logger"

else:

    def loggable(func):
        return func

    def gloggable(func):
        return func


@user_admin(AdminPerms.CAN_CHANGE_INFO)
async def log_settings(update: Update, context: CallbackContext) -> None:
    chat = update.effective_chat
    chat_set = sql.get_chat_setting(chat_id=chat.id)
    if not chat_set:
        sql.set_chat_setting(
            setting=sql.LogChannelSettings(chat.id, True, True, True, True, True)
        )
    btn = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(text="Warn", callback_data="log_tog_warn"),
            InlineKeyboardButton(text="Action", callback_data="log_tog_act"),
        ],
        [
            InlineKeyboardButton(text="Join", callback_data="log_tog_join"),
            InlineKeyboardButton(text="Leave", callback_data="log_tog_leave"),
        ],
        [InlineKeyboardButton(text="Report", callback_data="log_tog_rep")],
    ])
    msg = update.effective_message
    await msg.reply_text("Toggle channel log settings", reply_markup=btn)


async def log_setting_callback(update: Update, context: CallbackContext) -> None:
    cb = update.callback_query
    user = cb.from_user
    chat = cb.message.chat

    if not await is_user_admin(update, user.id):
        await cb.answer("You aren't admin", show_alert=True)
        return

    setting = cb.data.replace("log_tog_", "")
    chat_set = sql.get_chat_setting(chat_id=chat.id)
    if not chat_set:
        sql.set_chat_setting(
            setting=sql.LogChannelSettings(chat.id, True, True, True, True, True)
        )

    t = sql.get_chat_setting(chat.id)
    if setting == "warn":
        r = t.toggle_warn()
        await cb.answer(f"Warning log set to {r}")
        return
    if setting == "act":
        r = t.toggle_action()
        await cb.answer(f"Action log set to {r}")
        return
    if setting == "join":
        r = t.toggle_joins()
        await cb.answer(f"Join log set to {r}")
        return
    if setting == "leave":
        r = t.toggle_leave()
        await cb.answer(f"Leave log set to {r}")
        return
    if setting == "rep":
        r = t.toggle_report()
        await cb.answer(f"Report log set to {r}")
        return

    await cb.answer("Idk what to do")


if is_module_loaded(FILENAME):
    RAJNI_PTB.add_handler(CommandHandler("logchannel", logging))
    RAJNI_PTB.add_handler(CommandHandler("setlog", setlog))
    RAJNI_PTB.add_handler(CommandHandler("unsetlog", unsetlog))
    RAJNI_PTB.add_handler(CommandHandler("logsettings", log_settings))
    RAJNI_PTB.add_handler(
        CallbackQueryHandler(log_setting_callback, pattern=r"log_tog_.*")
    )