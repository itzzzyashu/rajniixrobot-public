import asyncio
import contextlib
import html
import importlib

import json
import re
import signal
import time
import traceback
from typing import Optional

from telegram import (
    Chat,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    Message,
    Update,
    User,
)
from telegram.constants import ChatType, ParseMode
from telegram.error import (
    BadRequest,
    ChatMigrated,
    Forbidden,
    NetworkError,
    TelegramError,
    TimedOut,
)
from telegram.ext import CallbackContext, CallbackQueryHandler, MessageHandler, filters
from telegram.helpers import escape_markdown
from telethon.errors import FloodWaitError

import RajniiRobot.modules.sql.users_sql as sql
from RajniiRobot import (
    BOT_NAME,
    BOT_START_GIF,
    BOT_START_PIC,
    BOT_USERNAME,
    DONATION_LINK,
    ERROR_LOGS,
    GLOBAL_LOGS,
    LOGGER,
    OWNER_ID,
    OWNER_USERNAME,
    RAJNI_PTB,
    SOURCE_CODE,
    SUPPORT_CHAT,
    TOKEN,
    UPDATES_LOGS,
    StartTime,
    close_aiohttp_session,
    close_http_client,
    init_aiohttp_session,
    init_arq_client,
    init_http_client,
    telethn,
    ubot,
)
from RajniiRobot.modules import ALL_MODULES
from RajniiRobot.modules.disable import DisableAbleCommandHandler
from RajniiRobot.modules.helper_funcs.chat_status import is_user_admin
from RajniiRobot.modules.helper_funcs.misc import paginate_modules
from RajniiRobot.strings import (
    ABOUT_SECTION_STRING,
    ADMIN_SETUP_STRING,
    ANTISPAM_SETUP_STRING,
    CREDITS_SECTION_STRING,
    DONATE_SECTION_STRING,
    HELP_GROUP_STRING,
    HELP_SECTION_STRING,
    MANUAL_SECTION_STRING,
    START_GROUP_STRING,
    START_SECTION_STRING,
    SUPPORT_SECTION_STRING,
    TANDC_SECTION_STRING,
)

# Data Sets
IMPORTED = {}
MIGRATEABLE = []
HELPABLE = {}
STATS = []
USER_INFO = []
DATA_IMPORT = []
DATA_EXPORT = []
CHAT_SETTINGS = {}
USER_SETTINGS = {}
GDPR = []
FAILED_PLUGINS = []
SUCCESS_PLUGINS = []

# Import Modules
for module_name in ALL_MODULES:
    try:
        # Try importing the module
        imported_module = importlib.import_module(f"RajniiRobot.modules.{module_name}")
        SUCCESS_PLUGINS.append(module_name)
        
        # Set a default mod_name if not already set
        if not hasattr(imported_module, "__mod_name__"):
            imported_module.__mod_name__ = imported_module.__name__

        # Ensure no duplicates of module names
        if imported_module.__mod_name__.lower() not in IMPORTED:
            IMPORTED[imported_module.__mod_name__.lower()] = imported_module
        else:
            raise Exception(f"[{BOT_NAME}] | Can't have two modules with the same name: {module_name}. Please change one.")

        # Add to helpable, migrateable, and other lists if attributes exist
        if hasattr(imported_module, "__help__") and imported_module.__help__:
            HELPABLE[imported_module.__mod_name__.lower()] = imported_module

        if hasattr(imported_module, "__migrate__"):
            MIGRATEABLE.append(imported_module)

        if hasattr(imported_module, "__stats__"):
            STATS.append(imported_module)

        if hasattr(imported_module, "__gdpr__"):
            GDPR.append(imported_module)

        if hasattr(imported_module, "__user_info__"):
            USER_INFO.append(imported_module)

        if hasattr(imported_module, "__import_data__"):
            DATA_IMPORT.append(imported_module)

        if hasattr(imported_module, "__export_data__"):
            DATA_EXPORT.append(imported_module)

        if hasattr(imported_module, "__chat_settings__"):
            CHAT_SETTINGS[imported_module.__mod_name__.lower()] = imported_module

        if hasattr(imported_module, "__user_settings__"):
            USER_SETTINGS[imported_module.__mod_name__.lower()] = imported_module

    except Exception as e:
        # Log the error and add the module to the failed list
        FAILED_PLUGINS.append(module_name)
        LOGGER.error(f"[{BOT_NAME}] | Failed to load plugin {module_name}: {e}: {traceback.format_exc()}")

# Log the loaded and failed plugins
LOGGER.info(f"[{BOT_NAME}] | Successfully loaded plugins: {SUCCESS_PLUGINS}\n\n")
if FAILED_PLUGINS:
    LOGGER.warning(f"[{BOT_NAME}] | Failed to load plugins: {FAILED_PLUGINS}\n\n")


# Get Readable Time Format
def get_readable_time(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds == 0:
        return "0s"

    count = 0
    ping_time = ""
    time_list: list[str] = []
    time_suffix_list = ["s", "m", "h", "days"]

    while count < 4:
        count += 1
        remainder, result = divmod(seconds, 60) if count < 3 else divmod(seconds, 24)
        if seconds == 0 and remainder == 0:
            break
        time_list.append(f"{int(result)}{time_suffix_list[count - 1]}")
        seconds = int(remainder)

    if len(time_list) == 4:
        ping_time += f"{time_list.pop()}, "

    time_list.reverse()
    ping_time += ":".join(time_list)

    return ping_time


# Debugging handlers
async def test(update: Update, context: CallbackContext):
    # LOGGER.debug(eval(str(update)))
    # await update.effective_message.reply_text("Hola tester! _I_ *have* `markdown`", parse_mode=ParseMode.MARKDOWN)
    if update.effective_message:
        await update.effective_message.reply_text("This person edited a message")
        LOGGER.debug(f"[{BOT_NAME}] | Debug: ", update.effective_message)


async def error_handler(update: object, context: CallbackContext):
    """Log the error and send a telegram message to notify the developer."""
    LOGGER.error(msg=f"[{BOT_NAME}] | Exception while handling an update: ", exc_info=context.error)
    if context.error is not None:
        tb = "".join(
            traceback.format_exception(
                type(context.error), context.error, context.error.__traceback__
            )
        )
    else:
        tb = "No exception traceback available."

    update_dict = update.to_dict() if isinstance(update, Update) else {}
    update_json = json.dumps(update_dict, indent=2, ensure_ascii=False)

    # Keep total HTML message comfortably under Telegram's 4096-char limit with intact tags
    max_inner = 1800
    upd_escaped = html.escape(update_json[:max_inner])
    tb_escaped = html.escape(tb[-max_inner:])

    message = (
        "An exception was raised while handling an update\n"
        f"<pre>update = {upd_escaped}</pre>\n\n"
        f"<pre>{tb_escaped}</pre>"
    )
    if len(message) > 4096:
        message = message[:4090] + "</pre>"

    try:
        await context.bot.send_message(chat_id=OWNER_ID, text=message, parse_mode=ParseMode.HTML)
    except BadRequest:
        fallback = f"Error handling update: {context.error}\n\n{tb[-3500:]}"
        await context.bot.send_message(chat_id=OWNER_ID, text=fallback[:4096])


# Error Callback (kept for direct invocation if needed; use Application.add_error_handler for PTB updates)
async def error_callback(_: object, context: CallbackContext):
    if context.error is None:
        return
    try:
        raise context.error
    except BadRequest:
        pass
    except TimedOut:
        pass
    except NetworkError:
        pass
    except ChatMigrated:
        pass
    except TelegramError:
        pass


async def _reply_gif_or_text(message, gif_url: str | None, text: str, reply_markup=None, parse_mode=None):
    LOGGER.info(
        f"[{BOT_NAME}] | [DBG _reply_gif_or_text] chat_id=%s has_gif=%s text_len=%s parse_mode=%s",
        getattr(getattr(message, "chat", None), "id", None),
        bool(gif_url),
        len(text) if text is not None else 0,
        parse_mode,
    )
    if gif_url:
        try:
            res = await message.reply_animation(
                animation=gif_url,
                caption=text,
                parse_mode=parse_mode,
                reply_markup=reply_markup,
            )
            LOGGER.info(f"[{BOT_NAME}] | [DBG _reply_gif_or_text] reply_animation succeeded")
            return res
        except TelegramError as exc:
            LOGGER.warning(f"[{BOT_NAME}] | [DBG _reply_gif_or_text] reply_animation failed (%s); falling back to reply_text", exc)

    res = await message.reply_text(
        text=text,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
    LOGGER.info(f"[{BOT_NAME}] | [DBG _reply_gif_or_text] reply_text fallback succeeded")
    return res


# Start Handler
async def start(update: Update, context: CallbackContext):
    LOGGER.info("ok")
    chat = update.effective_chat
    msg = update.effective_message
    args = context.args or []
    LOGGER.info(
        f"[{BOT_NAME}] | [DBG start] chat_id=%s chat_type=%s user_id=%s args=%s text=%r",
        getattr(chat, "id", None),
        getattr(chat, "type", None),
        getattr(update.effective_user, "id", None),
        args,
        getattr(msg, "text", None),
    )
    uptime = get_readable_time(time.time() - StartTime)

    if chat and chat.type == ChatType.PRIVATE:
        if len(args) >= 1:
            arg_lower = args[0].lower()
            LOGGER.info(f"[{BOT_NAME}] | [DBG start] private deep-link arg_lower=%r", arg_lower)
            if arg_lower == "help":
                LOGGER.info(f"[{BOT_NAME}] | [DBG start] branching to send_help")
                await send_help(context, chat.id, HELP_SECTION_STRING)
            elif arg_lower.startswith("ghelp_"):
                mod = arg_lower.split("_", 1)[1]
                LOGGER.info(f"[{BOT_NAME}] | [DBG start] ghelp mod=%r in_helpable=%s", mod, bool(HELPABLE.get(mod, False)))
                if not HELPABLE.get(mod, False):
                    LOGGER.warning(f"[{BOT_NAME}] | [DBG start] unknown ghelp module %r; returning early", mod)
                    return
                await send_help(
                    context,
                    chat.id,
                    HELPABLE[mod].__help__,
                    InlineKeyboardMarkup([
                        [
                            InlineKeyboardButton(text="☆ Back", callback_data="help_back"),
                            InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                        ]
                    ]),
                )
            elif arg_lower == "markdownhelp":
                LOGGER.info(f"[{BOT_NAME}] | [DBG start] branching to extras.markdown_help_sender")
                await IMPORTED["extras"].markdown_help_sender(update, context)
            elif arg_lower == "disasters":
                LOGGER.info(f"[{BOT_NAME}] | [DBG start] branching to disasters.send_disasters")
                await IMPORTED["disasters"].send_disasters(update, context)
            elif arg_lower.startswith("stngs_"):
                match = re.match(r"stngs_(.*)", arg_lower)
                if match:
                    chat_id = int(match.group(1))
                    LOGGER.info(f"[{BOT_NAME}] | [DBG start] stngs target chat_id=%s", chat_id)
                    target_chat = await context.bot.get_chat(chat_id)
                    is_admin = await is_user_admin(target_chat, update.effective_user.id)
                    await send_settings(chat_id, update.effective_user.id, user=not is_admin)
            elif args[0][1:].isdigit() and "rules" in IMPORTED:
                LOGGER.info(f"[{BOT_NAME}] | [DBG start] branching to rules.send_rules")
                await IMPORTED["rules"].send_rules(update, args[0], from_pm=True)
            else:
                LOGGER.warning(f"[{BOT_NAME}] | [DBG start] private arg %r did not match any branch", args[0])
        else:
            LOGGER.info(f"[{BOT_NAME}] | [DBG start] formatting START_SECTION_STRING (bot_pic_set=%s)", bool(BOT_START_PIC))
            formatted = START_SECTION_STRING.format(
                escape_markdown(context.bot.first_name, version=1),
                BOT_START_PIC,
                escape_markdown(uptime, version=1),
                await sql.num_users(),
                await sql.num_chats(),
            )
            LOGGER.info(f"[{BOT_NAME}] | [DBG start] formatted len=%s; calling msg.reply_text", len(formatted))
            await msg.reply_text(
                formatted,
                parse_mode=ParseMode.MARKDOWN,
                link_preview_options=LinkPreviewOptions(is_disabled=False),
                read_timeout=60,
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(
                            text=f"Add {BOT_NAME} to your group",
                            url=f"https://telegram.me/{BOT_USERNAME}?startgroup=true",
                        )
                    ],
                    [
                        InlineKeyboardButton(text="☆ About", callback_data="about_section"),
                        InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                    ],
                    [
                        InlineKeyboardButton(text="☆ Powered by Unix System ☆", url="https://telegram.me/TeamUnixSystem")
                    ],
                ]),
            )
            LOGGER.info(f"[{BOT_NAME}] | [DBG start] private reply_text completed")
    else:
        LOGGER.info(f"[{BOT_NAME}] | [DBG start] non-private/group branch; calling _reply_gif_or_text")
        await _reply_gif_or_text(
            msg,
            BOT_START_GIF,
            START_GROUP_STRING.format(uptime),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(text="➥ Support", url=f"https://telegram.me/{SUPPORT_CHAT}"),
                    InlineKeyboardButton(text="➥ Updates", url=f"https://telegram.me/{UPDATES_LOGS}"),
                    InlineKeyboardButton(text="➥ Global", url=f"https://telegram.me/{GLOBAL_LOGS}"),
                ],
                [
                    InlineKeyboardButton(text="☆ Unix System ☆", url="https://telegram.me/TeamUnixSystem")
                ],
            ]),
        )
        LOGGER.info(f"[{BOT_NAME}] | [DBG start] group _reply_gif_or_text completed")


# Help Handler
async def send_help(context: CallbackContext, chat_id: int, text: str, keyboard=None):
    LOGGER.info(
        f"[{BOT_NAME}] | [DBG send_help] chat_id=%s text_len=%s custom_keyboard=%s helpable_count=%s",
        chat_id,
        len(text) if text is not None else 0,
        keyboard is not None,
        len(HELPABLE),
    )
    if not keyboard:
        keyboard = InlineKeyboardMarkup(paginate_modules(0, HELPABLE, "help"))
    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        parse_mode=ParseMode.MARKDOWN,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
        reply_markup=keyboard,
    )
    LOGGER.info(f"[{BOT_NAME}] | [DBG send_help] send_message completed for chat_id=%s", chat_id)


# Help Buttons Callback
async def help_button(update: Update, context: CallbackContext):
    query = update.callback_query
    mod_match = re.match(r"help_module\((.+?)\)", query.data)
    prev_match = re.match(r"help_prev\((.+?)\)", query.data)
    next_match = re.match(r"help_next\((.+?)\)", query.data)
    back_match = re.match(r"help_back", query.data)
    try:
        if mod_match:
            module = mod_match.group(1)
            text = f"Here is the help for *{HELPABLE[module].__mod_name__}* module:\n" + HELPABLE[module].__help__
            await query.message.edit_text(
                text=text,
                parse_mode=ParseMode.MARKDOWN,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
                reply_markup=InlineKeyboardMarkup([
                    [
                        InlineKeyboardButton(text="➥ Support", url=f"https://telegram.me/{SUPPORT_CHAT}"),
                        InlineKeyboardButton(text="➥ Updates", url=f"https://telegram.me/{UPDATES_LOGS}"),
                        InlineKeyboardButton(text="➥ Global", url=f"https://telegram.me/{GLOBAL_LOGS}"),
                    ],
                    [
                        InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                        InlineKeyboardButton(text="☆ Back", callback_data="help_back"),
                    ],
                ]),
            )
        elif prev_match:
            curr_page = int(prev_match[1])
            await query.message.edit_text(
                text=HELP_SECTION_STRING.format(context.bot.first_name, SUPPORT_CHAT, SUPPORT_CHAT),
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(paginate_modules(curr_page - 1, HELPABLE, "help")),
            )
        elif next_match:
            next_page = int(next_match[1])
            await query.message.edit_text(
                text=HELP_SECTION_STRING.format(context.bot.first_name, SUPPORT_CHAT, SUPPORT_CHAT),
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(paginate_modules(next_page + 1, HELPABLE, "help")),
            )
        elif back_match:
            await query.message.edit_text(
                text=HELP_SECTION_STRING.format(context.bot.first_name, SUPPORT_CHAT, SUPPORT_CHAT),
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(paginate_modules(0, HELPABLE, "help")),
            )
        await query.answer()
    except BadRequest:
        pass


# get Help Callback
async def get_help(update: Update, context: CallbackContext):
    chat: Optional[Chat] = update.effective_chat
    msg: Optional[Message] = update.effective_message
    args = msg.text.split(None, 1) if msg and msg.text else []
    LOGGER.info(
        f"[{BOT_NAME}] | [DBG get_help] chat_id=%s chat_type=%s user_id=%s args=%s",
        getattr(chat, "id", None),
        getattr(chat, "type", None),
        getattr(update.effective_user, "id", None),
        args,
    )
    if chat is None:
        LOGGER.warning(f"[{BOT_NAME}] | [DBG get_help] update.effective_chat is None; returning")
        return
    if chat.type != ChatType.PRIVATE:
        LOGGER.info("[DBG get_help] non-private chat; calling _reply_gif_or_text")
        await _reply_gif_or_text(
            msg,
            BOT_START_GIF,
            HELP_GROUP_STRING,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(text="☆ Help", url=f"https://telegram.me/{context.bot.username}?start=help")
                ]
            ]),
        )
        return
    elif len(args) >= 2 and any(args[1].lower() == x for x in HELPABLE):
        module = args[1].lower()
        LOGGER.info(f"[{BOT_NAME}] | [DBG get_help] module help requested for %r", module)
        text = f"Here is the available help for the *{HELPABLE[module].__mod_name__}* module:\n" + HELPABLE[module].__help__
        await send_help(
            context,
            chat.id,
            text,
            InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(text="➥ Support", url=f"https://telegram.me/{SUPPORT_CHAT}"),
                    InlineKeyboardButton(text="➥ Updates", url=f"https://telegram.me/{UPDATES_LOGS}"),
                    InlineKeyboardButton(text="➥ Global", url=f"https://telegram.me/{GLOBAL_LOGS}"),
                ],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Back", callback_data="help_back"),
                ],
            ]),
        )
    else:
        LOGGER.info(f"[{BOT_NAME}] | [DBG get_help] formatting main HELP_SECTION_STRING")
        help_text = HELP_SECTION_STRING.format(context.bot.first_name, SUPPORT_CHAT, SUPPORT_CHAT)
        await send_help(context, chat.id, help_text)


# Help Sections
async def about_callback_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    if query.data == "about_section":
        await query.message.edit_text(
            text=ABOUT_SECTION_STRING.format(
                context.bot.first_name,
                context.bot.first_name,
                SOURCE_CODE[0],
                SOURCE_CODE[2],
                SOURCE_CODE[3],
                SOURCE_CODE[1],
                SOURCE_CODE[2],
                SOURCE_CODE[3],
                SUPPORT_CHAT,
                UPDATES_LOGS,
            ),
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(text="➥ Credits", callback_data="credits_section"),
                    InlineKeyboardButton(text="➥ Support", callback_data="support_section"),
                    InlineKeyboardButton(text="➥ Manual", callback_data="manual_section"),
                ],
                [
                    InlineKeyboardButton(text="➥ T & C", callback_data="tandc_section")
                ],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
            ]),
        )
    elif query.data == "rajni_back":
        uptime = get_readable_time(time.time() - StartTime)
        await query.message.edit_text(
            START_SECTION_STRING.format(
                escape_markdown(context.bot.first_name, version=1),
                BOT_START_PIC,
                escape_markdown(uptime, version=1),
                await sql.num_users(),
                await sql.num_chats(),
            ),
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        text=f"▻ Add {BOT_NAME} to your group",
                        url=f"https://telegram.me/{BOT_USERNAME}?startgroup=true",
                    )
                ],
                [
                    InlineKeyboardButton(text="☆ About", callback_data="about_section"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
            ]),
            parse_mode=ParseMode.MARKDOWN,
            read_timeout=60,
            link_preview_options=LinkPreviewOptions(is_disabled=False),
        )


async def support_callback_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    if query.data == "support_section":
        await query.message.edit_text(
            text=SUPPORT_SECTION_STRING.format(SUPPORT_CHAT, UPDATES_LOGS),
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(text="Back", callback_data="about_section")],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
            ]),
        )


async def credits_callback_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    if query.data == "credits_section":
        await query.message.edit_text(
            text=CREDITS_SECTION_STRING.format(OWNER_USERNAME),
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(text="Back", callback_data="about_section")],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
            ]),
        )


async def term_condition_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    if query.data == "tandc_section":
        await query.message.edit_text(
            text=TANDC_SECTION_STRING.format(
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
                SUPPORT_CHAT,
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
                SUPPORT_CHAT,
            ),
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(text="Back", callback_data="about_section")],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
            ]),
        )


async def manual_callback_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    if query.data == "manual_section":
        await query.message.edit_text(
            text=MANUAL_SECTION_STRING.format(context.bot.first_name),
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        text="Add Me",
                        url=f"https://telegram.me/{BOT_USERNAME}?startgroup=true",
                    )
                ],
                [
                    InlineKeyboardButton(text="Admin Setup", callback_data="admin_setup_section"),
                    InlineKeyboardButton(text="Anti-Spam Setup", callback_data="antispam_setup_section"),
                ],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
                [InlineKeyboardButton(text="Back", callback_data="about_section")],
            ]),
        )


async def admin_setup_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    if query.data == "admin_setup_section":
        await query.message.edit_text(
            text=ADMIN_SETUP_STRING.format(
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
                context.bot.first_name,
            ),
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(text="Back", callback_data="manual_section"),
                    InlineKeyboardButton(text="About", callback_data="about_section"),
                ],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
            ]),
        )


async def antispam_setup_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    if query.data == "antispam_setup_section":
        await query.message.edit_text(
            text=ANTISPAM_SETUP_STRING,
            parse_mode=ParseMode.MARKDOWN,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(text="About", callback_data="about_section")],
                [
                    InlineKeyboardButton(text="☆ Home", callback_data="rajni_back"),
                    InlineKeyboardButton(text="☆ Help", callback_data="help_back"),
                ],
                [InlineKeyboardButton(text="Back", callback_data="manual_section")],
            ]),
        )


# Send Settings Handler
async def send_settings(chat_id: int, user_id: int, user: bool = False):
    if user:
        if USER_SETTINGS:
            settings = "\n\n".join(
                f"*{mod.__mod_name__}*:\n{mod.__user_settings__(user_id)}"
                for mod in USER_SETTINGS.values()
            )
            await RAJNI_PTB.bot.send_message(
                user_id,
                "These are your current settings:\n\n" + settings,
                parse_mode=ParseMode.MARKDOWN,
            )
        else:
            await RAJNI_PTB.bot.send_message(
                user_id,
                "Seems like there aren't any user specific settings available.",
                parse_mode=ParseMode.MARKDOWN,
            )
    else:
        if CHAT_SETTINGS:
            chat = await RAJNI_PTB.bot.get_chat(chat_id)
            await RAJNI_PTB.bot.send_message(
                user_id,
                text=f"Which module would you like to check {chat.title}'s settings for?",
                reply_markup=InlineKeyboardMarkup(paginate_modules(0, CHAT_SETTINGS, "stngs", chat=chat_id)),
            )
        else:
            await RAJNI_PTB.bot.send_message(
                user_id,
                text=(
                    "Seems like there aren't any chat settings available,\n"
                    "Send this in a group chat you're admin in to find its current settings!"
                ),
                parse_mode=ParseMode.MARKDOWN,
            )


# Settings Button Callback
async def settings_button(update: Update, context: CallbackContext):
    query = update.callback_query
    user = update.effective_user
    bot = context.bot
    mod_match = re.match(r"stngs_module\((.+?),(.+?)\)", query.data)
    prev_match = re.match(r"stngs_prev\((.+?),(.+?)\)", query.data)
    next_match = re.match(r"stngs_next\((.+?),(.+?)\)", query.data)
    back_match = re.match(r"stngs_back\((.+?)\)", query.data)
    try:
        if mod_match:
            chat_id = mod_match.group(1)
            module = mod_match.group(2)
            chat = await bot.get_chat(chat_id)
            await query.message.reply_text(
                text=(
                    f"*{escape_markdown(chat.title, version=1)}* has the following settings for the "
                    f"*{CHAT_SETTINGS[module].__mod_name__}* module:\n\n"
                    + CHAT_SETTINGS[module].__chat_settings__(chat_id, user.id)
                ),
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton(text="Back", callback_data=f"stngs_back({chat_id})")]
                ]),
            )
        elif prev_match:
            chat_id = prev_match.group(1)
            curr_page = int(prev_match[2])
            chat = await bot.get_chat(chat_id)
            await query.message.reply_text(
                text=f"Hi there! There are quite a few settings for {chat.title} - go ahead and pick what you're interested in.",
                reply_markup=InlineKeyboardMarkup(
                    paginate_modules(curr_page - 1, CHAT_SETTINGS, "stngs", chat=chat_id)
                ),
            )
        elif next_match:
            chat_id = next_match.group(1)
            next_page = int(next_match[2])
            chat = await bot.get_chat(chat_id)
            await query.message.reply_text(
                text=f"Hi there! There are quite a few settings for {chat.title} - go ahead and pick what you're interested in.",
                reply_markup=InlineKeyboardMarkup(
                    paginate_modules(next_page + 1, CHAT_SETTINGS, "stngs", chat=chat_id)
                ),
            )
        elif back_match:
            chat_id = back_match.group(1)
            chat = await bot.get_chat(chat_id)
            await query.message.reply_text(
                text=f"Hi there! There are quite a few settings for {escape_markdown(chat.title, version=1)} - go ahead and pick what you're interested in.",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(paginate_modules(0, CHAT_SETTINGS, "stngs", chat=chat_id)),
            )
        await query.answer()
        await query.message.delete()
    except BadRequest as excp:
        if excp.message in ("Message is not modified", "Query_id_invalid", "Message can't be deleted"):
            pass
        else:
            LOGGER.exception(f"[{BOT_NAME}] | Exception in settings buttons. %s", str(query.data))


async def get_settings(update: Update, context: CallbackContext):
    chat: Optional[Chat] = update.effective_chat
    user: Optional[User] = update.effective_user
    msg: Optional[Message] = update.effective_message

    if chat.type != ChatType.PRIVATE:
        if await is_user_admin(chat, user.id):
            text = "Click here to get this chat's settings, as well as yours."
        else:
            text = "Click here to check your settings."
        await msg.reply_text(
            text=text,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        text="☆ Settings",
                        url=f"https://telegram.me/{context.bot.username}?start=stngs_{chat.id}",
                    )
                ]
            ]),
        )
    else:
        await send_settings(chat.id, user.id, user=True)


async def donate(update: Update, context: CallbackContext):
  user = update.effective_message.from_user
  chat: Optional[Chat] = update.effective_chat
  bot = context.bot
  donate_promotional_buttons = [
      [
          InlineKeyboardButton(
              text="Updates", url=f"https://telegram.me/{UPDATES_LOGS}"
          ),
          InlineKeyboardButton(
              text="Support", url=f"https://telegram.me/{SUPPORT_CHAT}"
          ),
          InlineKeyboardButton(
              text="Global", url=f"https://telegram.me/{GLOBAL_LOGS}"
          ),
      ],
      [
          InlineKeyboardButton(
              text="Follow TeamUltraUnion (Github)",
              url="https://github.com/TeamUltraUnion",
          )
      ],
      [
          InlineKeyboardButton(
              text="Team Unix", url="https://telegram.me/TeamUnixSystem"
          ),
          InlineKeyboardButton(
              text="Mystical Illusion",
              url="https://telegram.com/MysticalIllusion",
          ),
      ],
  ]
  if chat.type == ChatType.PRIVATE:
    has_donation_url = isinstance(DONATION_LINK, str) and DONATION_LINK.strip().startswith((
        "http://",
        "https://",
        "tg://",
    ))
    donate_markup = (
        InlineKeyboardMarkup([[
            InlineKeyboardButton(
                text="Donate Now", url=DONATION_LINK.strip()
            )
        ]])
        if has_donation_url
        else None
    )
    await update.effective_message.reply_text(
        text=DONATE_SECTION_STRING,
        parse_mode=ParseMode.MARKDOWN,
        link_preview_options=LinkPreviewOptions(is_disabled=False),
        reply_markup=donate_markup,
    )
    if OWNER_ID != 254318997:
      await update.effective_message.reply_text(
          text=(
              "Thanks for supporting us! :D\nYou can join our Group & Channels"
              " instead too ;)"
          ),
          link_preview_options=LinkPreviewOptions(is_disabled=True),
          parse_mode=ParseMode.MARKDOWN,
          reply_markup=InlineKeyboardMarkup(donate_promotional_buttons),
      )
  else:
    try:
      await bot.send_message(
          user.id,
          DONATE_SECTION_STRING,
          parse_mode=ParseMode.MARKDOWN,
          link_preview_options=LinkPreviewOptions(is_disabled=True),
      )
      await update.effective_message.reply_text(
          text=(
              "I'm free for everyone❤️\njust donate by join updates channel &"
              " support chat as well."
          ),
          reply_markup=InlineKeyboardMarkup(donate_promotional_buttons),
      )
    except Forbidden:
      await update.effective_message.reply_text(
          "Contact me in PM first to get donation information."
      )

# Chats Migration
async def migrate_chats(update: Update, context: CallbackContext):
    msg: Optional[Message] = update.effective_message
    if msg.migrate_to_chat_id:
        old_chat = update.effective_chat.id
        new_chat = msg.migrate_to_chat_id
    elif msg.migrate_from_chat_id:
        old_chat = msg.migrate_from_chat_id
        new_chat = update.effective_chat.id
    else:
        return

    LOGGER.info(f"[{BOT_NAME}] | Migrating from %s, to %s", old_chat, new_chat)
    for mod in MIGRATEABLE:
        with contextlib.suppress(KeyError, AttributeError):
            await mod.__migrate__(old_chat, new_chat)
    LOGGER.info(f"[{BOT_NAME}] | Successfully migrated!")


async def safe_telethon_start():
    if telethn is None:
        LOGGER.warning(f"[{BOT_NAME}] | Telethon client is None; skipping.")
        return False

    while True:
        try:
            await telethn.start(bot_token=TOKEN)
            LOGGER.info(f"[{BOT_NAME}] | Telethon bot started successfully.")
            return True
        except FloodWaitError as e:
            wait = int(e.seconds) + 10
            LOGGER.warning(f"[{BOT_NAME}] | Telethon FloodWait: sleeping {wait}s")
            await asyncio.sleep(wait)
        except Exception as e:
            LOGGER.error(f"[{BOT_NAME}] | Telethon failed to start: {e}")
            LOGGER.error(f"[{BOT_NAME}] |\n\n", traceback.format_exc())
            return False


async def userbot_safe_start(client, name):
    if client is None:
        LOGGER.warning(f"[{BOT_NAME}] | {name} client is None; skipping.")
        return False

    while True:
        try:
            await client.connect()
            if not await client.is_user_authorized():
                LOGGER.warning(
                    f"[{BOT_NAME}] | {name} session is missing, expired, or unauthorized. "
                    "Skipping userbot startup (set a valid STRING_SESSION to enable it)."
                )
                await client.disconnect()
                return False

            await client.start()
            me = await client.get_me()
            username = f"@{me.username}" if me.username else me.first_name
            LOGGER.info(f"[{BOT_NAME}] | Connected to Userbot: {username} (ID: {me.id})")
            return True
        except FloodWaitError as e:
            wait = int(e.seconds) + 10
            LOGGER.warning(f"[{BOT_NAME}] | {name} FloodWait: sleeping {wait}s")
            await asyncio.sleep(wait)
        except Exception as e:
            LOGGER.error(f"[{BOT_NAME}] | {name} failed: {e}")
            LOGGER.error(f"[{BOT_NAME}] |\n\n", traceback.format_exc())
            return False


async def start_clients():
    LOGGER.info(f"[{BOT_NAME}] | Starting all Telegram clients concurrently...")
    results = await asyncio.gather(
        safe_telethon_start(),
        userbot_safe_start(ubot, "Userbot"),
        return_exceptions=True,
    )
    LOGGER.info(
        f"[{BOT_NAME}] | Telegram clients startup attempt complete. Statuses: {results}"
    )


# --- 3. HANDLER CONFIGURATION ---
def setup_handlers():
    RAJNI_PTB.add_handler(DisableAbleCommandHandler("start", start))
    RAJNI_PTB.add_handler(DisableAbleCommandHandler("test", test))
    RAJNI_PTB.add_handler(DisableAbleCommandHandler("help", get_help))
    RAJNI_PTB.add_handler(DisableAbleCommandHandler("settings", get_settings))
    RAJNI_PTB.add_handler(DisableAbleCommandHandler("donate", donate))

    RAJNI_PTB.add_handler(CallbackQueryHandler(help_button, pattern=r"help_.*"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(settings_button, pattern=r"stngs_"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(about_callback_handler, pattern=r"about_section"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(support_callback_handler, pattern=r"support_section"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(credits_callback_handler, pattern=r"credits_section"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(term_condition_handler, pattern=r"tandc_section"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(manual_callback_handler, pattern=r"manual_section"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(admin_setup_handler, pattern=r"admin_setup_section"))
    RAJNI_PTB.add_handler(CallbackQueryHandler(antispam_setup_handler, pattern=r"antispam_setup_section"))
    RAJNI_PTB.add_handler(MessageHandler(filters.StatusUpdate.MIGRATE, migrate_chats))
    RAJNI_PTB.add_error_handler(error_handler)
    LOGGER.info(f"[{BOT_NAME}] | [DBG setup_handlers] Registered start, get_help, and callback/message handlers")
    
    for grp, h_list in sorted(RAJNI_PTB.handlers.items()):
        LOGGER.info(f"[{BOT_NAME}] | [DBG handlers_dump] group=%s count=%s", grp, len(h_list))
        for idx, h in enumerate(h_list):
            cmds = getattr(h, "commands", None)
            cb_name = getattr(getattr(h, "callback", None), "__name__", repr(getattr(h, "callback", None)))
            if idx < 15 or (
                cmds and any(
                    c in (
                        "start", "help", "test", "settings", "donate"
                    ) for c in cmds
                )
            ):
                LOGGER.info(
                    f"[{BOT_NAME}] | [DBG handlers_dump]   [%s] type=%s cmds=%s cb=%s",
                    idx,
                    type(h).__name__,
                    cmds,
                    cb_name,
                )



SHUTTING_DOWN = False


def _normalize_chat_id(chat_target):
    if chat_target is None:
        return None
    val = str(chat_target).strip()
    if not val:
        return None
    if val.lstrip("-").isdigit():
        return int(val)
    return val if val.startswith("@") else f"@{val}"


async def shutdown():
    global SHUTTING_DOWN
    if SHUTTING_DOWN:
        return
    SHUTTING_DOWN = True

    LOGGER.info(f"[{BOT_NAME}] | Shutting down frameworks safely...")

    # 1. Shutdown Python-Telegram-Bot
    try:
        if getattr(RAJNI_PTB, "running", False):
            await RAJNI_PTB.stop()
        if RAJNI_PTB.updater and RAJNI_PTB.updater.running:
            await RAJNI_PTB.updater.stop()
        await RAJNI_PTB.shutdown()
        LOGGER.info(f"[{BOT_NAME}] | PTB closed cleanly.")
    except Exception as e:
        LOGGER.error(f"[{BOT_NAME}] | Error stopping PTB: {e}")

    # 2. Shutdown Telethon Clients (Main Telethon + Telethon Userbot)
    for telethon_client, name in [(telethn, "Telethon Main"), (ubot, "Userbot")]:
        try:
            if telethon_client and telethon_client.is_connected():
                await telethon_client.disconnect()
            LOGGER.info(f"[{BOT_NAME}] | {name} disconnected cleanly.")
        except Exception as e:
            LOGGER.error(f"[{BOT_NAME}] | Error disconnecting {name}: {e}")

    # 3. Final session cleanup
    try:
        if callable(globals().get("close_http_client")):
            await close_http_client()
    except Exception as e:
        LOGGER.error(f"[{BOT_NAME}] | Error closing HTTPX client: {e}")

    try:
        await close_aiohttp_session()
        LOGGER.info(f"[{BOT_NAME}] | Network session cleanup completed.")
    except Exception as e:
        LOGGER.error(f"Error closing aiohttp session: {e}")
    LOGGER.info(f"[{BOT_NAME}] | Shutdown complete.")


# --- 5. MAIN BOOTSTRAP SYSTEM ---
async def main():
    session_status = await init_aiohttp_session()
    if not session_status.get("status"):
        LOGGER.error(f"[{BOT_NAME}] | aiohttp session failed.")
        raise RuntimeError("aiohttp session initialization failed")

    http_status = await init_http_client()

    if not http_status:
        raise RuntimeError(f"[{BOT_NAME}] | HTTPX client initialization failed.")

    await init_arq_client(session_status["aiohttpsession"])
    await start_clients()

    await asyncio.sleep(2)

    for attempt in range(1, 4):
        try:
            await RAJNI_PTB.initialize()
            break
        except NetworkError as e:
            LOGGER.warning(
                f"[{BOT_NAME}] | PTB initialize attempt {attempt}/3 failed ({e}). Retrying..."
            )
            if attempt == 3:
                raise
            await asyncio.sleep(2 * attempt)

    setup_handlers()


    from telegram.ext import Application as _PTBApplication
    if not getattr(_PTBApplication.process_update, "_dbg_wrapped", False):
        _orig_app_process_update = _PTBApplication.process_update

        async def _dbg_app_process_update(self, update, *args, **kwargs):
            msg = getattr(update, "effective_message", None)
            txt = getattr(msg, "text", None)
            is_cmd = isinstance(txt, str) and txt.startswith(("/", "?", ".", "~", "+"))
            if is_cmd:
                LOGGER.info(
                    "[DBG app_proc_in] text=%r chat_id=%s user_id=%s",
                    txt[:50],
                    getattr(getattr(update, "effective_chat", None), "id", None),
                    getattr(getattr(update, "effective_user", None), "id", None),
                )
            try:
                res = await _orig_app_process_update(self, update, *args, **kwargs)
                if is_cmd:
                    LOGGER.info("[DBG app_proc_out] text=%r finished", txt[:50])
                return res
            except Exception as exc:
                if is_cmd:
                    LOGGER.exception("[DBG app_proc_exc] text=%r raised %s", txt[:50], type(exc).__name__)
                raise

        _dbg_app_process_update._dbg_wrapped = True
        _PTBApplication.process_update = _dbg_app_process_update

    _seen_handler_types = set()
    for _h_list in RAJNI_PTB.handlers.values():
        for _h in _h_list:
            _htype = type(_h)
            if _htype in _seen_handler_types or getattr(_htype.check_update, "_dbg_wrapped", False):
                continue
            _seen_handler_types.add(_htype)
            _orig_h_chk = _htype.check_update

            def _make_chk(_orig):
                def _dbg_h_chk(self, update):
                    msg = getattr(update, "effective_message", None)
                    txt = getattr(msg, "text", None)
                    is_cmd_txt = isinstance(txt, str) and txt.lstrip().startswith(("/", "?", ".", "~", "+"))
                    try:
                        res = _orig(self, update)
                        if is_cmd_txt and hasattr(self, "commands"):
                            LOGGER.info(
                                "[DBG cmd_eval] text=%r grp_check type=%s cmds=%s chat_id=%s res=%r",
                                txt[:40],
                                type(self).__name__,
                                sorted(getattr(self, "commands", [])),
                                getattr(getattr(update, "effective_chat", None), "id", None),
                                res,
                            )
                    except Exception as _chk_exc:
                        if is_cmd_txt:
                            LOGGER.exception(
                                "[DBG chk_err] text=%r type=%s cb=%s err=%s",
                                txt[:40],
                                type(self).__name__,
                                getattr(getattr(self, "callback", None), "__name__", repr(getattr(self, "callback", None))),
                                _chk_exc,
                            )
                        raise
                    if res is not None and res is not False and is_cmd_txt:
                        cb = getattr(self, "callback", None)
                        cb_name = getattr(cb, "__name__", repr(cb))
                        h_list = RAJNI_PTB.handlers.get(0, [])
                        idx = h_list.index(self) if self in h_list else -1
                        LOGGER.info(
                            "[DBG hit] text=%r group0_idx=%s type=%s cb=%s res=%r",
                            txt[:40],
                            idx,
                            type(self).__name__,
                            cb_name,
                            res,
                        )
                    return res
                _dbg_h_chk._dbg_wrapped = True
                return _dbg_h_chk

            _htype.check_update = _make_chk(_orig_h_chk)

    await RAJNI_PTB.start()
    LOGGER.info(f"[{BOT_NAME}] | PTB initialized and polling successfully.")

    if RAJNI_PTB.updater:
        await RAJNI_PTB.updater.start_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True,
        )
        LOGGER.info(f"[{BOT_NAME}] | PTB Polling started successfully.")
    
    log_chat = _normalize_chat_id(ERROR_LOGS)
    if log_chat is not None:
        try:
            LOGGER.info(
                f"[{BOT_NAME}] | Attempting to send online status at the ERROR LOGS Channel ({log_chat})."
            )
            await RAJNI_PTB.bot.send_message(log_chat, "I am now online!")
        except TelegramError as e:
            LOGGER.warning(f"{BOT_NAME} couldn't send log initialization alert: {e.message}")
    else:
        LOGGER.error(f"[{BOT_NAME}] | ERROR_LOGS Channel not mentioned.")

    support_handle = str(SUPPORT_CHAT or "").lstrip("@")
    LOGGER.info(f"[{BOT_NAME}] | TUU • Connection Successful!")
    LOGGER.info(f"[{BOT_NAME}] | TUU • {BOT_NAME} deployed, check @{support_handle}")
    LOGGER.info(f"[{BOT_NAME}] | TUU • entering main loop block.")

    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        LOGGER.info("Main loop task cancelled.")
    finally:
        await shutdown()



def _format_banner(bot_name: str, status: str, extra: str = "") -> str:
    lines = [
        "",
        "=" * 35,
        f"[{bot_name}] | TUU | {status}",
    ]
    if extra:
        lines.append(extra)
    lines.append("=" * 35)
    return "\n".join(lines)



async def _run_shutdown() -> None:
    if not SHUTTING_DOWN:
        with contextlib.suppress(KeyboardInterrupt, asyncio.CancelledError, Exception):
            await shutdown()


async def _cancel_pending_tasks(loop: asyncio.AbstractEventLoop) -> None:
    pending = [task for task in asyncio.all_tasks(loop) if not task.done()]
    for task in pending:
        task.cancel()
    if pending:
        with contextlib.suppress(KeyboardInterrupt, asyncio.CancelledError, Exception):
            await asyncio.gather(*pending, return_exceptions=True)


if __name__ == "__main__":
    LOGGER.info("=" * 50)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    main_task: asyncio.Task | None = None

    def signal_handler(sig: int) -> None:
        sig_name = (
            signal.Signals(sig).name
            if sig in signal.Signals._value2member_map_
            else str(sig)
        )
        LOGGER.info(
            "System interruption received (%s)! Triggering graceful termination...",
            sig_name,
        )
        if main_task and not main_task.done():
            main_task.cancel()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, signal_handler, sig)
        except NotImplementedError:
            pass

    try:
        main_task = loop.create_task(main())
        loop.run_until_complete(main_task)
        LOGGER.info(_format_banner(BOT_NAME, "BOT STOPPED CLEANLY"))
    except (asyncio.CancelledError, KeyboardInterrupt) as exc:
        label = (
            "SHUTDOWN THROUGH TERMINAL INTERRUPT"
            if isinstance(exc, KeyboardInterrupt)
            else "SHUTDOWN THROUGH SIGNAL"
        )
        LOGGER.info(_format_banner(BOT_NAME, label))
        if main_task and not main_task.done():
            main_task.cancel()
            with contextlib.suppress(
                KeyboardInterrupt, asyncio.CancelledError, Exception
            ):
                loop.run_until_complete(main_task)
        loop.run_until_complete(_run_shutdown())
    except Exception as e:
        LOGGER.error(
            _format_banner(
                BOT_NAME,
                "DEPLOYMENT CRITICAL FAILURE",
                f"\nError: {e}\n{traceback.format_exc()}",
            )
        )
        loop.run_until_complete(_run_shutdown())
    finally:
        with contextlib.suppress(
            KeyboardInterrupt, asyncio.CancelledError, Exception
        ):
            loop.run_until_complete(_cancel_pending_tasks(loop))
        with contextlib.suppress(
            KeyboardInterrupt, asyncio.CancelledError, Exception
        ):
            loop.run_until_complete(loop.shutdown_asyncgens())
        with contextlib.suppress(Exception):
            loop.close()