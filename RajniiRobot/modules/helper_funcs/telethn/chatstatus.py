from typing import Optional

from telethon.errors import RPCError, UserNotParticipantError
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.types import (
    ChannelParticipantAdmin,
    ChannelParticipantCreator,
    ChannelParticipantsAdmins,
)

from RajniiRobot import SUDO_USERS, telethn
from RajniiRobot.modules.helper_funcs.telethn import IMMUNE_USERS


def _get_admin_right(message, attr_name: str) -> bool:
    chat = getattr(message, "chat", None)
    admin_rights = getattr(chat, "admin_rights", None) if chat is not None else None
    if admin_rights is None:
        return False
    return bool(getattr(admin_rights, attr_name, False))


async def _is_channel_admin(chat_id: int, user_id: int) -> bool:
    try:
        participant = await telethn(GetParticipantRequest(chat_id, user_id))
        part = getattr(participant, "participant", participant)
        return isinstance(
            part, (ChannelParticipantAdmin, ChannelParticipantCreator)
        )
    except (UserNotParticipantError, RPCError, ValueError):
        return False


async def user_is_ban_protected(user_id: int, message) -> bool:
    if message.is_private or user_id in (IMMUNE_USERS or ()):
        return True
    if message.is_channel:
        return await _is_channel_admin(message.chat_id, user_id)
    try:
        async for user in telethn.iter_participants(
            message.chat_id, filter=ChannelParticipantsAdmins
        ):
            if user_id == user.id:
                return True
    except RPCError:
        return False
    return False


async def user_is_admin(user_id: int, message) -> bool:
    if message.is_private or user_id in (SUDO_USERS or ()):
        return True
    if message.is_channel:
        return await _is_channel_admin(message.chat_id, user_id)
    try:
        async for user in telethn.iter_participants(
            message.chat_id, filter=ChannelParticipantsAdmins
        ):
            if user_id == user.id:
                return True
    except RPCError:
        return False
    return False


async def bot_is_admin(chat_id: int) -> bool:
    mebot = await telethn.get_me()
    if mebot is None:
        return False
    try:
        async for user in telethn.iter_participants(
            chat_id, filter=ChannelParticipantsAdmins
        ):
            if mebot.id == user.id:
                return True
    except RPCError:
        return False
    return False


async def is_user_in_chat(chat_id: int, user_id: int) -> bool:
    try:
        async for user in telethn.iter_participants(chat_id):
            if user_id == user.id:
                return True
    except RPCError:
        return False
    return False


async def can_change_info(message) -> bool:
    return _get_admin_right(message, "change_info")


async def can_ban_users(message) -> bool:
    return _get_admin_right(message, "ban_users")


async def can_pin_messages(message) -> bool:
    return _get_admin_right(message, "pin_messages")


async def can_invite_users(message) -> bool:
    return _get_admin_right(message, "invite_users")


async def can_add_admins(message) -> bool:
    return _get_admin_right(message, "add_admins")


async def can_delete_messages(message) -> bool:
    if message.is_private:
        return True
    return _get_admin_right(message, "delete_messages")


async def user_can_purge(user_id: int, message) -> bool:
    if message.is_private or user_id in (SUDO_USERS or ()):
        return True
    try:
        perms = await telethn.get_permissions(message.chat_id, user_id)
    except RPCError:
        return False
    return bool(getattr(perms, "delete_messages", False))