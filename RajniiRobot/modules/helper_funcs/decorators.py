from typing import List, Optional

from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    InlineQueryHandler,
    MessageHandler,
)
from telegram.ext.filters import BaseFilter

from RajniiRobot import BOT_NAME, LOGGER, RAJNI_PTB as app
from RajniiRobot.modules.disable import (
    DisableAbleCommandHandler,
    DisableAbleMessageHandler,
)


class Rajnii_TG_Handler:
    def __init__(self, app: Application):
        self.app: Application = app

    def _add_to_group(self, handler, group: Optional[int]):
        if group is not None:
            self.app.add_handler(handler, group=group)
        else:
            self.app.add_handler(handler)

    def command(
        self,
        command: str,
        filters: Optional[BaseFilter] = None,
        admin_ok: bool = False,
        pass_chat_data: bool = False,
        run_async: bool = True,
        can_disable: bool = True,
        group: Optional[int] = 40,
    ):
        def _command(func):
            if can_disable:
                handler = DisableAbleCommandHandler(
                    command, func, filters=filters, admin_ok=admin_ok
                )
            else:
                handler = CommandHandler(command, func, filters=filters)
            self._add_to_group(handler, group)
            LOGGER.debug(
                f"[{BOT_NAME} CMD] Loaded handler {command} for function "
                f"{func.__name__} in group {group}"
            )
            return func

        return _command

    def message(
        self,
        pattern: Optional[BaseFilter] = None,
        can_disable: bool = True,
        block: bool = True,
        group: Optional[int] = 60,
        friendly=None,
    ):
        resolved_filter: BaseFilter
        if isinstance(pattern, str):
            resolved_filter = filters.Regex(pattern)
        elif pattern is None:
            resolved_filter = filters.ALL
        else:
            resolved_filter = pattern

        def _message(func):
            if can_disable:
                handler = DisableAbleMessageHandler(
                    resolved_filter, func, friendly=friendly
                )
            else:
                handler = MessageHandler(resolved_filter, func, block=block)
            self._add_to_group(handler, group)
            LOGGER.debug(
                f"[{BOT_NAME} MSG] Loaded filter pattern {resolved_filter} for function "
                f"{func.__name__} in group {group}"
            )
            return func

        return _message

    def callbackquery(self, pattern: Optional[str] = None, group: Optional[int] = None):
        def _callbackquery(func):
            handler = CallbackQueryHandler(callback=func, pattern=pattern)
            self._add_to_group(handler, group)
            LOGGER.debug(
                f"[{BOT_NAME} CALLBACK] Loaded callbackquery handler with pattern "
                f"{pattern} for function {func.__name__}"
            )
            return func

        return _callbackquery

    def inlinequery(
        self,
        pattern: Optional[str] = None,
        pass_user_data: bool = True,
        pass_chat_data: bool = True,
        chat_types: Optional[List[str]] = None,
        group: Optional[int] = None,
    ):
        def _inlinequery(func):
            handler = InlineQueryHandler(
                callback=func,
                pattern=pattern,
                chat_types=chat_types,
            )
            self._add_to_group(handler, group)
            LOGGER.debug(
                f"[{BOT_NAME} INLINE] Loaded inlinequery handler with pattern "
                f"{pattern} for function {func.__name__} | PASSES USER DATA: "
                f"{pass_user_data} | PASSES CHAT DATA: {pass_chat_data} | "
                f"CHAT TYPES: {chat_types}"
            )
            return func

        return _inlinequery


rajnii_cmd = Rajnii_TG_Handler(app).command
rajnii_msg = Rajnii_TG_Handler(app).message
rajnii_callback = Rajnii_TG_Handler(app).callbackquery
rajnii_inline = Rajnii_TG_Handler(app).inlinequery