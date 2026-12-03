import base64
import contextlib
import json
import zlib
from asyncio import sleep
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse, urlunparse

import base58
import requests
from Crypto import Hash, Protocol, Random
from Crypto.Cipher import AES
from Crypto.Hash import SHA256  # ensures Hash.SHA256 is loaded
from Crypto.Protocol import KDF  # ensures Protocol.KDF is loaded
from telegram import Bot, InlineKeyboardButton
from telegram.constants import MessageLimit, ParseMode
from telegram.error import TelegramError

from RajniiRobot import NO_LOAD

MAX_MESSAGE_LENGTH = MessageLimit.MAX_TEXT_LENGTH


class EqInlineKeyboardButton(InlineKeyboardButton):
    def __eq__(self, other):
        return isinstance(other, InlineKeyboardButton) and self.text == other.text

    def __lt__(self, other):
        return isinstance(other, InlineKeyboardButton) and self.text < other.text

    def __gt__(self, other):
        return isinstance(other, InlineKeyboardButton) and self.text > other.text


async def delete(delmsg, timer: float):
    await sleep(timer)
    with contextlib.suppress(TelegramError, AttributeError):
        await delmsg.delete()


def split_message(msg: str) -> List[str]:
    if len(msg) <= MAX_MESSAGE_LENGTH:
        return [msg]

    lines = msg.splitlines(True)
    small_msg = ""
    result: List[str] = []

    for line in lines:
        if len(line) > MAX_MESSAGE_LENGTH:
            if small_msg:
                result.append(small_msg)
                small_msg = ""
            for i in range(0, len(line), MAX_MESSAGE_LENGTH):
                result.append(line[i : i + MAX_MESSAGE_LENGTH])
            continue

        if len(small_msg) + len(line) <= MAX_MESSAGE_LENGTH:
            small_msg += line
        else:
            result.append(small_msg)
            small_msg = line

    if small_msg:
        result.append(small_msg)

    return result


def paginate_modules(
    _: int, module_dict: Dict, prefix: str, chat=None
) -> List[List[EqInlineKeyboardButton]]:
    modules = sorted(
        [
            EqInlineKeyboardButton(
                x.__mod_name__,
                callback_data=(
                    f"{prefix}_module({chat},{x.__mod_name__.lower()})"
                    if chat
                    else f"{prefix}_module({x.__mod_name__.lower()})"
                ),
            )
            for x in module_dict.values()
        ]
    )

    pairs: List[List[EqInlineKeyboardButton]] = [
        list(row) for row in zip(modules[::3], modules[1::3], modules[2::3])
    ]
    remainder = len(modules) % 3
    if remainder:
        pairs.append(modules[-remainder:])
    else:
        pairs.append([EqInlineKeyboardButton("[► Back ◄]", callback_data="rajnii_back")])

    return pairs


async def send_to_list(
    bot: Bot,
    send_to: list,
    message: str,
    markdown: bool = False,
    html: bool = False,
) -> None:
    if html and markdown:
        raise ValueError("Can only send with either markdown or HTML!")

    parse_mode = (
        ParseMode.MARKDOWN if markdown else ParseMode.HTML if html else None
    )
    for user_id in set(send_to):
        with contextlib.suppress(TelegramError):
            await bot.send_message(user_id, message, parse_mode=parse_mode)


def build_keyboard(buttons):
    keyb: List[List[InlineKeyboardButton]] = []
    for btn in buttons:
        if btn.same_line and keyb:
            keyb[-1].append(InlineKeyboardButton(btn.name, url=btn.url))
        else:
            keyb.append([InlineKeyboardButton(btn.name, url=btn.url)])
    return keyb


def revert_buttons(buttons):
    return "".join(
        f"\n[{btn.name}](buttonurl://{btn.url}:same)"
        if btn.same_line
        else f"\n[{btn.name}](buttonurl://{btn.url})"
        for btn in buttons
    )


def build_keyboard_parser(bot, chat_id, buttons):
    keyb: List[List[InlineKeyboardButton]] = []
    for btn in buttons:
        btn_url = btn.url
        if btn_url == "{rules}":
            btn_url = f"https://t.me/{bot.username}?start={chat_id}"
        if btn.same_line and keyb:
            keyb[-1].append(InlineKeyboardButton(btn.name, url=btn_url))
        else:
            keyb.append([InlineKeyboardButton(btn.name, url=btn_url)])
    return keyb


def is_module_loaded(name: str) -> bool:
    return name not in NO_LOAD


def upload_text(data: str) -> Optional[str]:
    passphrase = Random.get_random_bytes(32)
    salt = Random.get_random_bytes(8)
    key = KDF.PBKDF2(
        passphrase,
        salt,
        dkLen=32,
        count=100000,
        hmac_hash_module=SHA256,
    )
    compress = zlib.compressobj(wbits=-15)
    paste_blob = (
        compress.compress(
            json.dumps({"paste": data}, separators=(",", ":")).encode()
        )
        + compress.flush()
    )
    cipher = AES.new(key, AES.MODE_GCM)
    paste_meta = [
        [
            base64.b64encode(cipher.nonce).decode(),
            base64.b64encode(salt).decode(),
            100000,
            256,
            128,
            "aes",
            "gcm",
            "zlib",
        ],
        "syntaxhighlighting",
        0,
        0,
    ]
    cipher.update(json.dumps(paste_meta, separators=(",", ":")).encode())
    ct, tag = cipher.encrypt_and_digest(paste_blob)

    try:
        resp = requests.post(
            "https://bin.nixnet.services",
            headers={"X-Requested-With": "JSONHttpRequest"},
            data=json.dumps(
                {
                    "v": 2,
                    "adata": paste_meta,
                    "ct": base64.b64encode(ct + tag).decode(),
                    "meta": {"expire": "1week"},
                },
                separators=(",", ":"),
            ),
            timeout=15,
        )
        resp.raise_for_status()
        payload = resp.json()
        if not isinstance(payload, dict) or "url" not in payload:
            return None
        parsed_url = list(urlparse(urljoin("https://bin.nixnet.services", payload["url"])))
        parsed_url[5] = base58.b58encode(passphrase).decode()
        return urlunparse(parsed_url)
    except (requests.RequestException, ValueError, KeyError):
        return None