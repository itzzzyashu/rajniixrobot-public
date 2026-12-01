from functools import wraps

from telegram import ReplyParameters, error


async def send_message(message, *args, **kwargs):
    try:
        return await message.reply_text(*args, **kwargs)
    except error.BadRequest as err:
        if str(err) == "Reply message not found":
            kwargs.pop("reply_parameters", None)
            kwargs.pop("quote", None)
            return await message.reply_text(
                *args,
                reply_parameters=ReplyParameters(
                    message_id=message.message_id,
                    allow_sending_without_reply=True,
                ),
                **kwargs,
            )
        raise


def send_action(action):
    """Send `action` while processing a handler."""

    def decorator(func):
        @wraps(func)
        async def command_func(update, context, *args, **kwargs):
            await context.bot.send_chat_action(
                chat_id=update.effective_chat.id, action=action
            )
            return await func(update, context, *args, **kwargs)

        return command_func

    return decorator