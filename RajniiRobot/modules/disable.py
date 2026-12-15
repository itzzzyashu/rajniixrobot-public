import asyncio
from typing import Union

from future.utils import string_types
from telegram import Update
from telegram.constants import ChatType, ParseMode
from telegram.ext import CallbackContext, CommandHandler, MessageHandler
from telegram.helpers import escape_markdown

from RajniiRobot import LOGGER, RAJNI_PTB
from RajniiRobot.modules.connection import connected
from RajniiRobot.modules.helper_funcs.alternate import send_message
from RajniiRobot.modules.helper_funcs.handlers import CMD_STARTERS
from RajniiRobot.modules.helper_funcs.misc import is_module_loaded

CMD_STARTERS = tuple(CMD_STARTERS)

FILENAME = __name__.rsplit(".", 1)[-1]

# If module is due to be loaded, then setup all the magical handlers
if is_module_loaded(FILENAME):
    from RajniiRobot.modules.helper_funcs.admin_status import user_is_admin
    from RajniiRobot.modules.helper_funcs.anonymous import user_admin
    from RajniiRobot.modules.sql import disable_sql as sql

    DISABLE_CMDS = []
    DISABLE_OTHER = []
    ADMIN_CMDS = []

    class DisableAbleCommandHandler(CommandHandler):

        def __init__(
            self,
            command,
            callback,
            block=False,
            admin_ok=False,
            **kwargs,
        ):
            super().__init__(command, callback, block=block, **kwargs)
            self.admin_ok = admin_ok

            if isinstance(command, string_types):
                DISABLE_CMDS.append(command)
                if admin_ok:
                    ADMIN_CMDS.append(command)
            else:
                DISABLE_CMDS.extend(command)
                if admin_ok:
                    ADMIN_CMDS.extend(command)

        def check_update(self, update: object):
            if not isinstance(update, Update) or not update.effective_message:
                return None
            message = update.effective_message

            if message.text and len(message.text) > 1:
                fst_word = message.text.split(None, 1)[0]
                if len(fst_word) > 1 and any(
                    fst_word.startswith(start) for start in CMD_STARTERS
                ):
                    args = message.text.split()[1:]
                    command = fst_word[1:].split("@", 1)
                    cmd_name = command[0].lower()

                    allowed_cmds = {c.lower() for c in self.commands}
                    if cmd_name not in allowed_cmds:
                        return None

                    chat = update.effective_chat
                    user = update.effective_user
                    LOGGER.info(
                        "[DBG disable] cmd=%r raw_parts=%s chat_id=%s chat_type=%s user_id=%s self_cmds=%s",
                        cmd_name,
                        command,
                        getattr(chat, "id", None),
                        getattr(chat, "type", None),
                        getattr(user, "id", None),
                        sorted(self.commands),
                    )

                    if len(command) == 2:
                        bot_username = getattr(RAJNI_PTB.bot, "username", None)
                        if not bot_username or command[1].lower() != bot_username.lower():
                            LOGGER.warning(
                                "[DBG disable] cmd=%r mention mismatch: target=%r bot_username=%r -> None",
                                cmd_name,
                                command[1],
                                bot_username,
                            )
                            return None

                    filter_result = True
                    if self.filters:
                        res = self.filters.check_update(update)
                        if asyncio.iscoroutine(res):
                            res.close()
                            filter_result = True
                        else:
                            filter_result = bool(res)

                    LOGGER.info(
                        "[DBG disable] cmd=%r filter_result=%r admin_ok=%s",
                        cmd_name,
                        filter_result,
                        self.admin_ok,
                    )
                    if filter_result:
                        if chat and sql.is_command_disabled(chat.id, cmd_name):
                            LOGGER.warning(
                                "[DBG disable] cmd=%r is disabled in chat_id=%s",
                                cmd_name,
                                chat.id,
                            )
                            if not self.admin_ok:
                                LOGGER.warning(
                                    "[DBG disable] cmd=%r blocked (not admin_ok) -> None",
                                    cmd_name,
                                )
                                return None

                            admin_check = user_is_admin(update, user.id) if user else False
                            if asyncio.iscoroutine(admin_check):
                                admin_check.close()
                                admin_check = False

                            if not user or not admin_check:
                                LOGGER.warning(
                                    "[DBG disable] cmd=%r blocked (user %s not admin) -> None",
                                    cmd_name,
                                    getattr(user, "id", None),
                                )
                                return None

                        LOGGER.info("[DBG disable] cmd=%r MATCHED; returning args=%s", cmd_name, args)
                        return args, filter_result

                    LOGGER.warning("[DBG disable] cmd=%r filter_result falsy -> False", cmd_name)
                    return False
            return None

        def collect_additional_context(self, context, update, application, check_result):
            if isinstance(check_result, (tuple, list)) and check_result:
                context.args = check_result[0] if isinstance(check_result[0], list) else []
            else:
                msg = update.effective_message if isinstance(update, Update) else None
                context.args = msg.text.split()[1:] if msg and msg.text else []

    class DisableAbleMessageHandler(MessageHandler):

        def __init__(
            self,
            pattern,
            callback,
            block=False,
            friendly="",
            **kwargs,
        ):
            super().__init__(pattern, callback, block=block, **kwargs)
            DISABLE_OTHER.append(friendly or pattern)
            self.friendly = friendly or pattern

        def check_update(self, update: object):
            if isinstance(update, Update) and update.effective_message:
                chat = update.effective_chat
                filter_result = True
                if self.filters:
                    res = self.filters.check_update(update)
                    if asyncio.iscoroutine(res):
                        res.close()
                        filter_result = True
                    else:
                        filter_result = bool(res)

                disabled = bool(chat and sql.is_command_disabled(chat.id, self.friendly))
                matched = bool(filter_result) and not disabled
                if (
                    matched
                    and update.effective_message.text
                    and update.effective_message.text.startswith(CMD_STARTERS)
                ):
                    LOGGER.info(
                        "[DBG disable msg] friendly=%r text=%r chat_id=%s disabled=%s -> %s",
                        self.friendly,
                        update.effective_message.text[:40],
                        getattr(chat, "id", None),
                        disabled,
                        matched,
                    )
                return matched
            return None

    @user_admin
    async def disable(update: Update, context: CallbackContext) -> None:
        chat = update.effective_chat
        user = update.effective_user
        args = context.args

        conn = await connected(
            context.bot,
            update,
            chat,
            user.id,
            need_admin=True,
        )
        if conn:
            chat = await RAJNI_PTB.bot.get_chat(conn)
            chat_name = chat.title
        else:
            if update.effective_message.chat.type == ChatType.PRIVATE:
                await send_message(
                    update.effective_message,
                    "This command meant to be used in group not in PM",
                )
                return ""
            chat = update.effective_chat
            chat_name = update.effective_message.chat.title

        if len(args) >= 1:
            disable_cmd = args[0]
            if disable_cmd.startswith(CMD_STARTERS):
                disable_cmd = disable_cmd[1:]

            if disable_cmd in set(DISABLE_CMDS + DISABLE_OTHER):
                sql.disable_command(chat.id, disable_cmd)
                if conn:
                    text = f"Disabled the use of `{disable_cmd}` command in *{chat_name}*!"
                else:
                    text = f"Disabled the use of `{disable_cmd}` command!"
                await send_message(
                    update.effective_message,
                    text,
                    parse_mode=ParseMode.MARKDOWN,
                )
            else:
                await send_message(
                    update.effective_message,
                    "This command can't be disabled",
                )
        else:
            await send_message(update.effective_message, "What should I disable?")

    @user_admin
    async def enable(update: Update, context: CallbackContext) -> None:
        chat = update.effective_chat
        user = update.effective_user
        args = context.args

        conn = await connected(
            context.bot,
            update,
            chat,
            user.id,
            need_admin=True,
        )
        if conn:
            chat = await RAJNI_PTB.bot.get_chat(conn)
            chat_id = conn
            chat_name = chat.title
        else:
            if update.effective_message.chat.type == ChatType.PRIVATE:
                await send_message(
                    update.effective_message,
                    "This command is meant to be used in group not in PM",
                )
                return ""
            chat = update.effective_chat
            chat_id = update.effective_chat.id
            chat_name = update.effective_message.chat.title

        if len(args) >= 1:
            enable_cmd = args[0]
            if enable_cmd.startswith(CMD_STARTERS):
                enable_cmd = enable_cmd[1:]

            if sql.enable_command(chat_id, enable_cmd):
                if conn:
                    text = f"Enabled the use of `{enable_cmd}` command in *{chat_name}*!"
                else:
                    text = f"Enabled the use of `{enable_cmd}` command!"
                await send_message(
                    update.effective_message,
                    text,
                    parse_mode=ParseMode.MARKDOWN,
                )
            else:
                await send_message(
                    update.effective_message,
                    "Is that even disabled?",
                )
        else:
            await send_message(update.effective_message, "What should I enable?")

    @user_admin
    async def list_cmds(update: Update, context: CallbackContext) -> None:
        if DISABLE_CMDS + DISABLE_OTHER:
            result = "".join(
                f" - `{escape_markdown(str(cmd))}`\n"
                for cmd in set(DISABLE_CMDS + DISABLE_OTHER)
            )
            await update.effective_message.reply_text(
                f"The following commands are toggleable:\n{result}",
                parse_mode=ParseMode.MARKDOWN,
            )
        else:
            await update.effective_message.reply_text(
                "No commands can be disabled."
            )

    def build_curr_disabled(chat_id: Union[str, int]) -> str:
        disabled = sql.get_all_disabled(chat_id)
        if not disabled:
            return "No commands are disabled!"

        result = "".join(f" - `{escape_markdown(cmd)}`\n" for cmd in disabled)
        return f"The following commands are currently restricted:\n{result}"

    async def commands(update: Update, context: CallbackContext) -> None:
        chat = update.effective_chat
        user = update.effective_user
        conn = await connected(
            context.bot,
            update,
            chat,
            user.id,
            need_admin=True,
        )
        if conn:
            chat = await RAJNI_PTB.bot.get_chat(conn)
            chat_id = conn
        else:
            if update.effective_message.chat.type == ChatType.PRIVATE:
                await send_message(
                    update.effective_message,
                    "This command is meant to use in group not in PM",
                )
                return ""
            chat = update.effective_chat
            chat_id = update.effective_chat.id

        text = build_curr_disabled(chat_id)
        await send_message(
            update.effective_message,
            text,
            parse_mode=ParseMode.MARKDOWN,
        )

    def __import_data__(chat_id, data):
        disabled = data.get("disabled", {})
        for disable_cmd in disabled:
            sql.disable_command(chat_id, disable_cmd)

    def __stats__():
        return f"➛ {sql.num_disabled()} disabled items, across {sql.num_chats()} chats."

    def __migrate__(old_chat_id, new_chat_id):
        sql.migrate_chat(old_chat_id, new_chat_id)

    def __chat_settings__(chat_id, user_id):
        return build_curr_disabled(chat_id)

    __mod_name__ = "Disabling"

    __help__ = """
  ➛ /cmds*:* check the current status of disabled commands
    *Admins only:*
  ➛ /enable <cmd name>*:* enable that command
  ➛ /disable <cmd name>*:* disable that command
  ➛ /enablemodule <module name>*:* enable all commands in that module
  ➛ /disablemodule <module name>*:* disable all commands in that module
  ➛ /listcmds*:* list all possible toggleable commands
    """

    RAJNI_PTB.add_handler(CommandHandler("disable", disable))
    RAJNI_PTB.add_handler(CommandHandler("enable", enable))
    RAJNI_PTB.add_handler(CommandHandler(["cmds", "disabled"], commands))
    RAJNI_PTB.add_handler(CommandHandler("listcmds", list_cmds))

else:
    DisableAbleCommandHandler = CommandHandler
    DisableAbleMessageHandler = MessageHandler