from enum import IntEnum, unique

from telegram import Message

from RajniiRobot.modules.helper_funcs.string_handling import button_markdown_parser


@unique
class Types(IntEnum):
    TEXT = 0
    BUTTON_TEXT = 1
    STICKER = 2
    DOCUMENT = 3
    PHOTO = 4
    AUDIO = 5
    VOICE = 6
    VIDEO = 7
    VIDEO_NOTE = 8


def _parse_reply_media(reply_msg: Message, msgtext: str, entities):
    if reply_msg.sticker:
        return reply_msg.sticker.file_id, Types.STICKER, ""
    if reply_msg.document:
        text, _ = button_markdown_parser(msgtext, entities=entities)
        return reply_msg.document.file_id, Types.DOCUMENT, text
    if reply_msg.photo:
        text, _ = button_markdown_parser(msgtext, entities=entities)
        return reply_msg.photo[-1].file_id, Types.PHOTO, text
    if reply_msg.audio:
        text, _ = button_markdown_parser(msgtext, entities=entities)
        return reply_msg.audio.file_id, Types.AUDIO, text
    if reply_msg.voice:
        text, _ = button_markdown_parser(msgtext, entities=entities)
        return reply_msg.voice.file_id, Types.VOICE, text
    if reply_msg.video:
        text, _ = button_markdown_parser(msgtext, entities=entities)
        return reply_msg.video.file_id, Types.VIDEO, text
    if reply_msg.video_note:
        return reply_msg.video_note.file_id, Types.VIDEO_NOTE, ""
    return None, None, ""


def get_note_type(msg: Message):
    data_type = None
    content = None
    text = ""
    raw_text = msg.text or msg.caption or ""
    args = raw_text.split(None, 2)
    note_name = args[1] if len(args) >= 2 else None
    buttons = []

    if len(args) >= 3:
        offset = len(args[2]) - len(raw_text)
        text, buttons = button_markdown_parser(
            args[2],
            entities=msg.parse_entities() or msg.parse_caption_entities(),
            offset=offset,
        )
        data_type = Types.BUTTON_TEXT if buttons else Types.TEXT
    elif msg.reply_to_message:
        reply_msg = msg.reply_to_message
        entities = reply_msg.parse_entities() or reply_msg.parse_caption_entities()
        msgtext = reply_msg.text or reply_msg.caption or ""
        if len(args) >= 2 and reply_msg.text:
            text, buttons = button_markdown_parser(msgtext, entities=entities)
            data_type = Types.BUTTON_TEXT if buttons else Types.TEXT
        else:
            content, data_type, media_text = _parse_reply_media(
                reply_msg, msgtext, entities
            )
            if media_text:
                text = media_text
            if reply_msg.caption:
                _, buttons = button_markdown_parser(msgtext, entities=entities)

        if buttons and not text and note_name:
            text = note_name

    return note_name, text, data_type, content, buttons


def get_welcome_type(msg: Message):
    data_type = None
    content = None
    text = ""
    raw_text = msg.text or msg.caption or ""
    args = raw_text.split(None, 1)
    buttons = []

    if len(args) >= 2:
        offset = len(args[1]) - len(raw_text)
        text, buttons = button_markdown_parser(
            args[1],
            entities=msg.parse_entities() or msg.parse_caption_entities(),
            offset=offset,
        )
        data_type = Types.BUTTON_TEXT if buttons else Types.TEXT
    elif msg.reply_to_message:
        reply_msg = msg.reply_to_message
        entities = reply_msg.parse_entities() or reply_msg.parse_caption_entities()
        msgtext = reply_msg.text or reply_msg.caption or ""
        if len(args) >= 1 and reply_msg.text:
            text, buttons = button_markdown_parser(msgtext, entities=entities)
            data_type = Types.BUTTON_TEXT if buttons else Types.TEXT
        else:
            content, data_type, media_text = _parse_reply_media(
                reply_msg, msgtext, entities
            )
            if media_text:
                text = media_text
            if reply_msg.caption:
                _, buttons = button_markdown_parser(msgtext, entities=entities)

    return text, data_type, content, buttons


def get_filter_type(msg: Message):
    msg_words = msg.text.split() if msg.text else []
    if not msg.reply_to_message and msg.text and len(msg_words) >= 3:
        content = None
        text = msg.text.split(None, 2)[2]
        data_type = Types.TEXT
    elif msg.reply_to_message and msg.reply_to_message.text and len(msg_words) >= 2:
        content = None
        text = msg.reply_to_message.text
        data_type = Types.TEXT
    elif msg.reply_to_message:
        reply_msg = msg.reply_to_message
        if reply_msg.sticker:
            content = reply_msg.sticker.file_id
            text = None
            data_type = Types.STICKER
        elif reply_msg.document:
            content = reply_msg.document.file_id
            text = reply_msg.caption
            data_type = Types.DOCUMENT
        elif reply_msg.photo:
            content = reply_msg.photo[-1].file_id
            text = reply_msg.caption
            data_type = Types.PHOTO
        elif reply_msg.audio:
            content = reply_msg.audio.file_id
            text = reply_msg.caption
            data_type = Types.AUDIO
        elif reply_msg.voice:
            content = reply_msg.voice.file_id
            text = reply_msg.caption
            data_type = Types.VOICE
        elif reply_msg.video:
            content = reply_msg.video.file_id
            text = reply_msg.caption
            data_type = Types.VIDEO
        elif reply_msg.video_note:
            content = reply_msg.video_note.file_id
            text = None
            data_type = Types.VIDEO_NOTE
        else:
            text = None
            data_type = None
            content = None
    else:
        text = None
        data_type = None
        content = None

    return text, data_type, content


def get_message_type(msg: Message):
    data_type = None
    content = None
    text = ""
    raw_text = msg.text or msg.caption or ""
    args = raw_text.split(None, 1)
    buttons = []

    if len(args) >= 2:
        offset = len(args[1]) - len(raw_text)
        text, buttons = button_markdown_parser(
            args[1],
            entities=msg.parse_entities() or msg.parse_caption_entities(),
            offset=offset,
        )
        data_type = Types.BUTTON_TEXT if buttons else Types.TEXT
    elif msg.reply_to_message:
        reply_msg = msg.reply_to_message
        entities = reply_msg.parse_entities() or reply_msg.parse_caption_entities()
        msgtext = reply_msg.text or reply_msg.caption or ""
        if len(args) >= 1 and reply_msg.text:
            text, buttons = button_markdown_parser(msgtext, entities=entities)
            data_type = Types.BUTTON_TEXT if buttons else Types.TEXT
        else:
            content, data_type, media_text = _parse_reply_media(
                reply_msg, msgtext, entities
            )
            if media_text:
                text = media_text
            if reply_msg.caption:
                _, buttons = button_markdown_parser(msgtext, entities=entities)

    return text, data_type, content, buttons