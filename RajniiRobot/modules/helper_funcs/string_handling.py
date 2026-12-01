import re
import time
import typing
from typing import Dict, List

import bleach
import emoji
import markdown2
from telegram import MessageEntity
from telegram.helpers import escape_markdown

MATCH_MD = re.compile(
    r"\*(.*?)\*|"
    r"_(.*?)_|"
    r"`(.*?)`|"
    r"(?<!\\)(\[.*?\])(\(.*?\))|"
    r"(?P<esc>[*_`\[])",
)

LINK_REGEX = re.compile(r"(?<!\\)\[.+?\]\((.*?)\)")
LINK_REGEX_v2 = re.compile(r"(?<!\\)\[(.+?)\]\((.*?)\)")
BTN_URL_REGEX = re.compile(r"(\[([^\[]+?)\]\(buttonurl:(?:/{0,2})(.+?)(:same)?\))")


def _selective_escape(to_parse: str) -> str:
    """Escape unformatted markdown characters outside valid spans."""
    offset = 0
    for match in MATCH_MD.finditer(to_parse):
        if match.group("esc"):
            ent_start = match.start()
            to_parse = (
                to_parse[: ent_start + offset] + "\\" + to_parse[ent_start + offset :]
            )
            offset += 1
    return to_parse


def _calc_emoji_offset(to_calc: str) -> int:
    """Calculate UTF-16 code-unit offset shift caused by multi-codepoint emojis."""
    if not to_calc:
        return 0
    if hasattr(emoji, "emoji_list"):
        total = 0
        for item in emoji.emoji_list(to_calc):
            em = item.get("emoji", "")
            if em:
                total += len(em.encode("utf-16-le")) // 2 - 1
        return total
    emoticons = emoji.get_emoji_regexp().finditer(to_calc)
    return sum(len(e.group(0).encode("utf-16-le")) // 2 - 1 for e in emoticons)


async def extract_time_seconds(message, time_val: str):
    if not time_val:
        await message.reply_text("Invalid time amount specified.")
        return ""
    if any(time_val.endswith(unit) for unit in ("m", "h", "d", "w", "s")):
        unit = time_val[-1]
        time_num = time_val[:-1]
        if not time_num.isdigit():
            await message.reply_text("Invalid time amount specified.")
            return ""
        val = int(time_num)
        if unit == "s":
            return val
        if unit == "m":
            return val * 60
        if unit == "h":
            return val * 60 * 60
        if unit == "d":
            return val * 24 * 60 * 60
        if unit == "w":
            return val * 24 * 60 * 60 * 7
        return ""
    await message.reply_text(
        f"That isn't a valid time - {time_val[-1]} is not a valid number"
    )
    return ""


def markdown_parser(
    txt: str,
    entities: Dict[MessageEntity, str] = None,
    offset: int = 0,
) -> str:
    """Parse a string, escaping invalid markdown characters while preserving entities."""
    if not entities:
        entities = {}
    if not txt:
        return ""
    prev = 0
    res = ""
    for ent, ent_text in entities.items():
        if ent.offset < -offset:
            continue
        start = ent.offset + offset
        end = ent.offset + offset + ent.length - 1
        if ent.type not in ("code", "url", "text_link"):
            continue
        count = _calc_emoji_offset(txt[:start])
        start -= count
        end -= count
        if ent.type == "url":
            if any(
                match.start(1) <= start and end <= match.end(1)
                for match in LINK_REGEX_v2.finditer(txt)
            ):
                continue
            res += _selective_escape(txt[prev:start] or "") + escape_markdown(ent_text)
        elif ent.type == "code":
            res += f"{_selective_escape(txt[prev:start])}`{ent_text}`"
        elif ent.type == "text_link":
            res += f"{_selective_escape(txt[prev:start])}[{ent_text}]({ent.url})"
        end += 1
        prev = end
    res += _selective_escape(txt[prev:])
    return res


def button_markdown_parser(
    txt: str,
    entities: Dict[MessageEntity, str] = None,
    offset: int = 0,
) -> typing.Tuple[str, List]:
    markdown_note = markdown_parser(txt, entities, offset)
    prev = 0
    note_data = ""
    buttons = []
    for match in BTN_URL_REGEX.finditer(markdown_note):
        n_escapes = 0
        to_check = match.start(1) - 1
        while to_check >= 0 and markdown_note[to_check] == "\\":
            n_escapes += 1
            to_check -= 1
        if n_escapes % 2 == 0:
            buttons.append((match.group(2), match.group(3), bool(match.group(4))))
            note_data += markdown_note[prev : match.start(1)]
            prev = match.end(1)
        else:
            note_data += markdown_note[prev : to_check + 1]
            prev = match.start(1)
    note_data += markdown_note[prev:]
    return note_data, buttons


def escape_invalid_curly_brackets(text: str, valids: List[str]) -> str:
    new_text = ""
    idx = 0
    while idx < len(text):
        if text[idx] == "{":
            if idx + 1 < len(text) and text[idx + 1] == "{":
                idx += 2
                new_text += "{{{{"
                continue
            matched_valid = None
            for v in valids:
                if text[idx:].startswith("{" + v + "}"):
                    matched_valid = v
                    break
            if matched_valid is not None:
                new_text += text[idx : idx + len(matched_valid) + 2]
                idx += len(matched_valid) + 2
                continue
            new_text += "{{"
        elif text[idx] == "}":
            if idx + 1 < len(text) and text[idx + 1] == "}":
                idx += 2
                new_text += "}}}}"
                continue
            new_text += "}}"
        else:
            new_text += text[idx]
        idx += 1
    return new_text


SMART_OPEN = "“"
SMART_CLOSE = "”"
START_CHAR = ("'", '"', SMART_OPEN)


def split_quotes(text: str) -> List:
    if not text or not any(text.startswith(char) for char in START_CHAR):
        return text.split(None, 1)
    counter = 1
    while counter < len(text):
        if text[counter] == "\\":
            counter += 2
            continue
        if text[counter] == text[0] or (
            text[0] == SMART_OPEN and text[counter] == SMART_CLOSE
        ):
            break
        counter += 1
    else:
        return text.split(None, 1)
    key = remove_escapes(text[1:counter].strip())
    rest = text[counter + 1 :].strip()
    if not key:
        key = text[0] + text[0]
    return list(filter(None, [key, rest]))


def remove_escapes(text: str) -> str:
    res = []
    idx = 0
    while idx < len(text):
        if text[idx] == "\\" and idx + 1 < len(text):
            res.append(text[idx + 1])
            idx += 2
        else:
            res.append(text[idx])
            idx += 1
    return "".join(res)


def escape_chars(text: str, to_escape: List[str]) -> str:
    escape_set = set(to_escape) | {"\\"}
    new_text = []
    for ch in text:
        if ch in escape_set:
            new_text.append("\\")
        new_text.append(ch)
    return "".join(new_text)


async def extract_time(message, time_val: str):
    if not time_val:
        await message.reply_text("Invalid time amount specified.")
        return ""
    if any(time_val.endswith(unit) for unit in ("m", "h", "d")):
        unit = time_val[-1]
        time_num = time_val[:-1]
        if not time_num.isdigit():
            await message.reply_text("Invalid time amount specified.")
            return ""
        val = int(time_num)
        if unit == "m":
            return int(time.time() + val * 60)
        if unit == "h":
            return int(time.time() + val * 60 * 60)
        if unit == "d":
            return int(time.time() + val * 24 * 60 * 60)
        return ""
    await message.reply_text(
        f"Invalid time type specified. Expected m,h, or d, got: {time_val[-1]}"
    )
    return ""


def markdown_to_html(text: str) -> str:
    text = text.replace("*", "**")
    text = text.replace("`", "```")
    text = text.replace("~", "~~")
    rendered = markdown2.markdown(text, extras=["strike", "underline"])
    cleaned = bleach.clean(
        rendered,
        strip=True,
        tags=["strong", "em", "a", "code", "pre", "strike", "u"],
    )
    return cleaned.rstrip("\n")