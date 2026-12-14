from typing import List, Optional, Tuple

from telegram import Message, MessageEntity
from telegram.error import BadRequest

from RajniiRobot import LOGGER, RAJNI_PTB
from RajniiRobot.modules.users import get_user_id


def _get_bot(message: Message):
    get_bot = getattr(message, "get_bot", None)
    if callable(get_bot):
        bot = get_bot()
        if bot is not None:
            return bot
    return getattr(message, "_bot", None) or RAJNI_PTB.bot


def id_from_reply(message: Message) -> Tuple[Optional[int], Optional[str]]:
    prev_message = message.reply_to_message
    if not prev_message:
        return None, None

    user_id = prev_message.from_user.id if prev_message.from_user else None
    if prev_message.sender_chat:
        user_id = prev_message.sender_chat.id

    if not message.text:
        return user_id, ""

    res = message.text.split(None, 1)
    if len(res) < 2:
        return user_id, ""
    return user_id, res[1]


async def extract_user(message: Message, args: List[str]) -> Optional[int]:
    user_id, _ = await extract_user_and_text(message, args)
    return user_id


async def extract_user_and_text(
    message: Message, args: List[str]
) -> Tuple[Optional[int], Optional[str]]:
    prev_message = message.reply_to_message
    msg_text = message.text or ""
    split_text = msg_text.split(None, 1)

    if len(split_text) < 2:
        return id_from_reply(message)

    text_to_parse = split_text[1]
    text = ""
    entities = list(message.parse_entities([MessageEntity.TEXT_MENTION]).keys())
    ent = entities[0] if entities else None

    if ent and ent.offset == len(msg_text) - len(text_to_parse) and ent.user:
        user_id = ent.user.id
        text = msg_text[ent.offset + ent.length :]
    elif args and args[0].startswith("@"):
        clean_username = args[0].rstrip(",.;!?")
        user_id = await get_user_id(clean_username)
        if not user_id:
            await message.reply_text(
                "No idea who this user is. You'll be able to interact with them if you "
                "reply to that person's message instead, or forward one of that user's messages."
            )
            return None, None
        res = msg_text.split(None, 2)
        if len(res) >= 3:
            text = res[2]
    elif args and args[0].lstrip("-").isdigit():
        user_id = int(args[0])
        res = msg_text.split(None, 2)
        if len(res) >= 3:
            text = res[2]
    elif prev_message:
        user_id, text = id_from_reply(message)
    else:
        return None, None

    if user_id is None:
        return None, None

    bot = _get_bot(message)
    try:
        await bot.get_chat(user_id)
    except BadRequest as excp:
        if excp.message.lower() in ("user_id_invalid", "chat not found"):
            await message.reply_text(
                "I don't seem to have interacted with this user before - please forward a message from "
                "them to give me control! (like a voodoo doll, I need a piece of them to be able "
                "to execute certain commands...)"
            )
        else:
            LOGGER.exception("Exception %s on user %s", excp.message, user_id)
        return None, None

    return user_id, text


def extract_text(message: Message) -> Optional[str]:
    return (
        message.text
        or message.caption
        or (message.sticker.emoji if message.sticker else None)
    )


async def extract_unt_fedban(
    message: Message, args: List[str]
) -> Tuple[Optional[int], Optional[str]]:
    prev_message = message.reply_to_message
    msg_text = message.text or ""
    split_text = msg_text.split(None, 1)

    if len(split_text) < 2:
        return id_from_reply(message)

    text_to_parse = split_text[1]
    text = ""
    entities = list(message.parse_entities([MessageEntity.TEXT_MENTION]).keys())
    ent = entities[0] if entities else None

    if ent and ent.offset == len(msg_text) - len(text_to_parse) and ent.user:
        user_id = ent.user.id
        text = msg_text[ent.offset + ent.length :]
    elif args and args[0].startswith("@"):
        clean_username = args[0].rstrip(",.;!?")
        user_id = await get_user_id(clean_username)
        if not user_id:
            await message.reply_text(
                "I don't have users on my DB. You will be able to interact with them if you "
                "reply to the person's message, or forward one of the user's message"
            )
            return None, None
        res = msg_text.split(None, 2)
        if len(res) >= 3:
            text = res[2]
    elif args and args[0].lstrip("-").isdigit():
        user_id = int(args[0])
        res = msg_text.split(None, 2)
        if len(res) >= 3:
            text = res[2]
    elif prev_message:
        user_id, text = id_from_reply(message)
    else:
        return None, None

    if user_id is None:
        return None, None

    bot = _get_bot(message)
    try:
        await bot.get_chat(user_id)
    except BadRequest as excp:
        err_msg = excp.message.lower()
        if err_msg in ("user_id_invalid", "chat not found") and not isinstance(
            user_id, int
        ):
            await message.reply_text(
                "I seem to have never interacted with this user "
                "Previously - please forward a message from them to give me control! "
                "(Like a voodoo doll, I need a piece to be able to "
                "run a certain command ...)"
            )
            return None, None
        if err_msg != "chat not found":
            LOGGER.exception("Exception %s on user %s", excp.message, user_id)
            return None, None
        if not isinstance(user_id, int):
            return None, None

    return user_id, text


async def extract_user_fban(message: Message, args: List[str]) -> Optional[int]:
    user_id, _ = await extract_unt_fedban(message, args)
    return user_id