import inspect
import asyncio
import contextlib
import datetime
import html
import os

import requests
import telethon
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    MessageEntity,
    MessageOriginUser,
    Update,
)
from telegram.constants import ChatType, MessageLimit, ParseMode
from telegram.error import BadRequest
from telegram.ext import CallbackContext
from telegram.helpers import escape_markdown, mention_html
from telethon import events
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.types import (
    ChannelParticipantsAdmins,
    InputMessagesFilterContacts,
    InputMessagesFilterDocument,
    InputMessagesFilterGeo,
    InputMessagesFilterGif,
    InputMessagesFilterMusic,
    InputMessagesFilterPhotos,
    InputMessagesFilterRoundVideo,
    InputMessagesFilterUrl,
    InputMessagesFilterVideo,
)

import RajniiRobot.modules.sql.userinfo_sql as sql
from RajniiRobot import (
    DEV_USERS,
    INFOPIC,
    OWNER_ID,
    RAJNI_PTB,
    SUDO_USERS,
    SUPPORT_USERS,
    TIGER_USERS,
    WHITELIST_USERS,
    telethn,
    ubot,
)
from RajniiRobot.__main__ import TOKEN, USER_INFO
from RajniiRobot.modules.disable import DisableAbleCommandHandler
from RajniiRobot.modules.helper_funcs.extraction import extract_user
from RajniiRobot.modules.helper_funcs.misc import delete
from RajniiRobot.modules.redis.afk_redis import afk_reason, is_user_afk
from RajniiRobot.modules.sql.clear_cmd_sql import get_clearcmd
from RajniiRobot.modules.sql.global_bans_sql import is_user_gbanned
from RajniiRobot.modules.sql.users_sql import get_user_num_chats
from RajniiRobot.utils.sections import section


# whois
def ReplyCheck(update):
  reply_id = None
  if update.is_reply:
    reply_id = update.reply_to_msg_id
  elif not update.sender.bot:
    reply_id = update.id
  return reply_id


infotext = (
    "**[{full_name}](tg://user?id={user_id})**\n"
    " * UserID: `{user_id}`\n"
    " * First Name: `{first_name}`\n"
    " * Last Name: `{last_name}`\n"
    " * Username: `{username}`\n"
    " * Last Online: `{last_online}`\n"
    " * Bio: {bio}"
)


def LastOnline(user):
  if user.bot:
    return ""
  if isinstance(user.status, events.status.UserStatusRecently):
    return "Recently"
  if isinstance(user.status, events.status.UserStatusWeek):
    return "Within the last week"
  if isinstance(user.status, events.status.UserStatusMonth):
    return "Within the last month"
  if isinstance(user.status, events.status.UserStatusEmpty):
    return "A long time ago :("
  if isinstance(user.status, events.status.UserStatusOnline):
    return "Currently Online"
  if isinstance(user.status, events.status.UserStatusOffline):
    return datetime.datetime.fromtimestamp(user.status.was_online).strftime(
        "%a, %d %b %Y, %H:%M:%S"
    )
  return "Unknown"


def FullName(user):
  return f"{user.first_name} {user.last_name}" if user.last_name else user.first_name


@telethn.on(events.NewMessage(pattern=r"^[/.\?-]whois(?:\s+(.*))?$", incoming=True))
async def whois(event):
  args = event.text.split(None, 1)
  get_user = None

  if not event.is_reply and len(args) == 1:
    get_user = event.sender_id
  elif len(args) == 1:
    reply = await event.get_reply_message()
    if reply:
      get_user = reply.sender_id
  elif len(args) > 1:
    get_user = args[1]
    with contextlib.suppress(ValueError):
      get_user = int(args[1])

  try:
    user = await telethn.get_entity(get_user)
  except Exception:
    await event.reply("I don't know that User.")
    return

  full_user = await telethn(telethon.tl.functions.users.GetFullUserRequest(id=user))
  bio = full_user.about if hasattr(full_user, "about") else None

  await event.reply(
      infotext.format(
          full_name=FullName(user),
          user_id=user.id,
          first_name=user.first_name,
          last_name=user.last_name or "",
          username=user.username or "",
          last_online=LastOnline(user),
          bio=bio or "`No bio set up.`",
      ),
      link_preview=False,
  )


async def biome(user_id):
  raw_bio = await sql.get_user_bio(user_id)
  raw_me = await sql.get_user_me_info(user_id)
  bio = html.escape(raw_bio or "")
  me = html.escape(raw_me or "")
  result = ""
  if me:
    result += f"<b>About user:</b>\n{me}\n"
  if bio:
    result += f"<b>What others say:</b>\n{bio}\n"
  result = result.strip("\n")
  return result


def no_by_per(totalhp, percentage):
  """
    rtype: num of `percentage` from total
    eg: 1000, 10 -> 10% of 1000 (100)
    """
  return totalhp * percentage / 100


def get_percentage(totalhp, earnedhp):
  """
    rtype: percentage of `totalhp` num
    eg: (1000, 100) will return 10%
    """

  matched_less = totalhp - earnedhp
  per_of_totalhp = 100 - matched_less * 100.0 / totalhp
  per_of_totalhp = str(int(per_of_totalhp))
  return per_of_totalhp


def get_readable_time(seconds: int) -> str:
  count = 0
  ping_time = ""
  time_list = []
  time_suffix_list = ["s", "m", "h", "days"]

  while count < 4:
    count += 1
    remainder, result = divmod(seconds, 60) if count < 3 else divmod(seconds, 24)
    if seconds == 0 and remainder == 0:
      break
    time_list.append(int(result))
    seconds = int(remainder)

  for x in range(len(time_list)):
    time_list[x] = str(time_list[x]) + time_suffix_list[x]
  if len(time_list) == 4:
    ping_time += f"{time_list.pop()}, "

  time_list.reverse()
  ping_time += ":".join(time_list)

  return ping_time


async def hpmanager(user):
  total_hp = (await get_user_num_chats(user.id) + 10) * 10

  if not is_user_gbanned(user.id):
    new_hp = total_hp

    if not user.username:
      new_hp -= no_by_per(total_hp, 25)
    try:
      await RAJNI_PTB.bot.get_user_profile_photos(user.id).photos[0][-1]
    except IndexError:
      new_hp -= no_by_per(total_hp, 25)
    if not await sql.get_user_me_info(user.id):
      new_hp -= no_by_per(total_hp, 20)
    if not await sql.get_user_bio(user.id):
      new_hp -= no_by_per(total_hp, 10)

    if is_user_afk(user.id):
      afkst = afk_reason(user.id)
      new_hp -= no_by_per(total_hp, 5) if afkst else no_by_per(total_hp, 7)

  else:
    new_hp = no_by_per(total_hp, 5)

  return {
      "earnedhp": int(new_hp),
      "totalhp": int(total_hp),
      "percentage": get_percentage(total_hp, new_hp),
  }


def make_bar(per):
  done = min(round(per / 10), 10)
  return "■" * done + "□" * (10 - done)


async def get_id(update: Update, context: CallbackContext) -> None:
  bot, args = context.bot, context.args
  message = update.effective_message
  chat = update.effective_chat
  msg = update.effective_message
  if user_id := await extract_user(msg, args):
    if msg.reply_to_message and isinstance(
        msg.reply_to_message.forward_origin, MessageOriginUser
    ):
      user1 = message.reply_to_message.from_user
      user2 = msg.reply_to_message.forward_origin.sender_user

      await msg.reply_text(
          f"➛ <b>Sender:</b> {mention_html(user2.id, user2.first_name)} -"
          f" <code>{user2.id}</code>.\n➛ <b>Forwarder:</b>"
          f" {mention_html(user1.id, user1.first_name)} -"
          f" <code>{user1.id}</code>.",
          parse_mode=ParseMode.HTML,
      )

    else:
      user = await bot.get_chat(user_id)
      await msg.reply_text(
          f"➛ <b>Replied to:</b> {mention_html(user.id, user.first_name)}\n➛"
          f" <b>ID of the user:</b> <code>{user.id}</code>",
          parse_mode=ParseMode.HTML,
      )

  elif chat.type == ChatType.PRIVATE:
    await msg.reply_text(
        f"➛ Your id is <code>{chat.id}</code>.", parse_mode=ParseMode.HTML
    )

  else:
    await msg.reply_text(
        f"➛ <b>User:</b> {mention_html(msg.from_user.id, msg.from_user.first_name)}\n"
        f"➛ <b>From User ID:</b> <code>{update.effective_message.from_user.id}</code>\n"
        f"➛ <b>This Group ID:</b> <code>{chat.id}</code>",
        parse_mode=ParseMode.HTML,
    )


@telethn.on(
    events.NewMessage(
        pattern="/ginfo ",
        from_users=(TIGER_USERS or [])
        + (SUDO_USERS or [])
        + (SUPPORT_USERS or []),
    ),
)
async def group_info(event) -> None:
  chat = event.text.split(" ", 1)[1]
  try:
    entity = await event.client.get_entity(chat)
    totallist = await event.client.get_participants(
        entity,
        filter=ChannelParticipantsAdmins,
    )
    ch_full = await event.client(GetFullChannelRequest(channel=entity))
  except Exception:
    await event.reply(
        "Can't for some reason, maybe it is a private one or that I am banned"
        " there.",
    )
    return
  msg = f"**ID**: `{entity.id}`"
  msg += f"\n**Title**: `{entity.title}`"
  msg += f"\n**Datacenter**: `{entity.photo.dc_id}`"
  msg += f"\n**Video PFP**: `{entity.photo.has_video}`"
  msg += f"\n**Supergroup**: `{entity.megagroup}`"
  msg += f"\n**Restricted**: `{entity.restricted}`"
  msg += f"\n**Scam**: `{entity.scam}`"
  msg += f"\n**Slowmode**: `{entity.slowmode_enabled}`"
  if entity.username:
    msg += f"\n**Username**: {entity.username}"
  msg += "\n\n**Member Stats:**"
  msg += f"\n`Admins:` `{len(totallist)}`"
  msg += f"\n`Users`: `{totallist.total}`"
  msg += "\n\n**Admins List:**"
  for x in totallist:
    msg += f"\n• [{x.id}](tg://user?id={x.id})"
  msg += f"\n\n**Description**:\n`{ch_full.full_chat.about}`"
  await event.reply(msg)


async def gifid(update: Update, context: CallbackContext) -> None:
  msg = update.effective_message
  if msg and msg.reply_to_message and msg.reply_to_message.animation:
    await msg.reply_text(
        f"Gif ID:\n<code>{msg.reply_to_message.animation.file_id}</code>",
        parse_mode=ParseMode.HTML,
    )
  else:
    await msg.reply_text("Please reply to a gif to get its ID.")


async def info(update: Update, context: CallbackContext) -> None:
  bot, args = context.bot, context.args
  message = update.effective_message
  chat = update.effective_chat
  user_id = await extract_user(update.effective_message, args)

  if user_id and user_id != 777000 and user_id != 1087968824:
    user = await bot.get_chat(user_id)

  elif user_id and user_id == 777000:
    await message.reply_text(
        "This is Telegram. Unless you manually entered this reserved account's"
        " ID, it is likely a old broadcast from a linked channel."
    )
    return

  elif user_id:
    await message.reply_text(
        "This is Group Anonymous Bot. Unless you manually entered this reserved"
        " account's ID, it is likely a broadcast from a linked channel or"
        " anonymously sent message."
    )
    return

  elif not message.reply_to_message and not args:
    user = message.from_user

  elif not message.reply_to_message and (
      not args
      or (
          len(args) >= 1
          and not args[0].startswith("@")
          and not args[0].lstrip("-").isdigit()
          and not message.parse_entities([MessageEntity.TEXT_MENTION])
      )
  ):
    delmsg = await message.reply_text("I can't extract a user from this.")

    if cleartime := (await get_clearcmd(chat.id, "info")):
      context.bot.run_async(delete, delmsg, cleartime.time)

    return

  else:
    return

  rep = await message.reply_text(
      "<code>Appraising...</code>", parse_mode=ParseMode.HTML
  )

  if hasattr(user, "type") and user.type != "private":
    text = (
        f"<b>Chat Info: </b>"
        f"\nID: <code>{user.id}</code>"
        f"\nTitle: {html.escape(user.title or '')}"
    )
    if user.username:
      text += f"\nUsername: @{html.escape(user.username)}"
    text += f"\nChat Type: {user.type.capitalize()}"

    if INFOPIC:
      try:
        full_chat = await bot.get_chat(user.id)
        if full_chat.photo and full_chat.photo.big_file_id:
          _file = await bot.get_file(full_chat.photo.big_file_id)
          pic_path = f"{user.id}.png"
          await _file.download_to_drive(custom_path=pic_path)

          with open(pic_path, "rb") as doc:
            await message.reply_document(
                document=doc,
                caption=text,
                parse_mode=ParseMode.HTML,
            )

          os.remove(pic_path)
        else:
          await message.reply_text(
              text,
              parse_mode=ParseMode.HTML,
              link_preview_options=LinkPreviewOptions(is_disabled=True),
          )
      except Exception:
        await message.reply_text(
            text,
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )

    else:
      await message.reply_text(
          text,
          parse_mode=ParseMode.HTML,
          link_preview_options=LinkPreviewOptions(is_disabled=True),
      )

  else:
    text = (
        f"<b>╔═━「 User info: 」</b>\n"
        f"➛ ID: <code>{user.id}</code>\n"
        f"➛ First Name:"
        f" {mention_html(user.id, user.first_name or 'Deleted Account')}"
    )

    if user.last_name:
      text += f"\n➛ Last Name: {html.escape(user.last_name)}"

    if user.username:
      text += f"\n➛ Username: @{html.escape(user.username)}"

    text += f"\n➛ Permalink: {mention_html(user.id, 'link')}"

    if chat.type != ChatType.PRIVATE and user.id != bot.id:
      _stext = "\n➛ Status: <code>{}</code>"

      if afk_st := is_user_afk(user.id):
        text += _stext.format("AFK")
      else:
        with contextlib.suppress(BadRequest):
          member = await bot.get_chat_member(chat.id, user.id)
          status = member.status
          if status == "left":
            text += _stext.format("Not here")
          elif status == "kicked":
            text += _stext.format("Banned")
          elif status == "member":
            text += _stext.format("Detected")
          elif status in {"administrator", "creator"}:
            text += _stext.format("Admin")

    if user.id == OWNER_ID:
      text += "\n\n➛ User level: <b>god</b>"

    elif user.id in DEV_USERS:
      text += "\n\n➛ User level: <b>developer</b>"

    elif user.id in SUDO_USERS:
      text += "\n\n➛ User level: <b>sudo</b>"

    elif user.id in SUPPORT_USERS:
      text += "\n\n➛ User level: <b>support</b>"

    elif user.id in WHITELIST_USERS:
      text += "\n\n➛ User level: <b>whitelist</b>"

    with contextlib.suppress(BadRequest):
      user_member = await chat.get_member(user.id)
      if user_member.status == "administrator":
        custom_title = getattr(user_member, "custom_title", None)
        if custom_title:
          text += f"\n\nAdmin Title:\n<b>{html.escape(custom_title)}</b>"

    for mod in USER_INFO:
      try:
        raw_mod_info = mod.__user_info__(user.id)
      except TypeError:
        raw_mod_info = mod.__user_info__(user.id, chat.id)
      if inspect.isawaitable(raw_mod_info):
        raw_mod_info = await raw_mod_info
      mod_info = (raw_mod_info or "").strip()
      if mod_info:
        text += "\n\n" + mod_info

    bio_section = await biome(user.id)
    if bio_section:
      text += "\n\n" + bio_section

    if INFOPIC:
      try:
        photos = await context.bot.get_user_profile_photos(user.id)
        profile = photos.photos[0][-1]
        _file = await bot.get_file(profile.file_id)
        pic_path = f"{user.id}.png"
        await _file.download_to_drive(custom_path=pic_path)

        with open(pic_path, "rb") as doc:
          await message.reply_document(
              document=doc,
              caption=text,
              reply_markup=InlineKeyboardMarkup([
                  [
                      InlineKeyboardButton(
                          "Health", url="https://t.me/Black_Knights_Union/33"
                      ),
                      InlineKeyboardButton(
                          "Disaster",
                          url="https://t.me/Black_Knights_Union/35",
                      ),
                  ],
                  [
                      InlineKeyboardButton(" [❌] ", callback_data="close"),
                  ],
              ]),
              parse_mode=ParseMode.HTML,
          )

        os.remove(pic_path)
      except (IndexError, Exception):
        await message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "Health", url="https://t.me/Black_Knights_Union/33"
                    ),
                    InlineKeyboardButton(
                        "Disaster", url="https://t.me/Black_Knights_Union/35"
                    ),
                ],
                [
                    InlineKeyboardButton(" [❌] ", callback_data="close"),
                ],
            ]),
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )

    else:
      await message.reply_text(
          text,
          parse_mode=ParseMode.HTML,
          link_preview_options=LinkPreviewOptions(is_disabled=True),
      )

  with contextlib.suppress(BadRequest):
    await rep.delete()


async def about_me(update: Update, context: CallbackContext) -> None:
  bot, args = context.bot, context.args
  message = update.effective_message
  user_id = await extract_user(message, args)

  user = await bot.get_chat(user_id) if user_id else message.from_user
  if info := (await sql.get_user_me_info(user.id)):
    await message.reply_text(
        f"*{user.first_name}*:\n{escape_markdown(info)}",
        parse_mode=ParseMode.MARKDOWN,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
  elif update.effective_message.reply_to_message:
    username = update.effective_message.reply_to_message.from_user.first_name
    await message.reply_text(
        f"{username} hasn't set an info message about themselves yet!",
    )
  else:
    await message.reply_text("There isnt one, use /setme to set one.")


async def set_about_me(update: Update, context: CallbackContext) -> None:
  message = update.effective_message
  user_id = message.from_user.id
  if user_id in [777000, 1087968824]:
    await update.effective_message.reply_text("Error! Forbidden")
    return
  bot = context.bot
  if update.effective_message.reply_to_message:
    repl_message = message.reply_to_message
    repl_user_id = repl_message.from_user.id
    if repl_user_id in [bot.id, 777000, 1087968824] and (user_id in DEV_USERS):
      user_id = repl_user_id
  text = message.text
  info = text.split(None, 1)
  if len(info) == 2:
    if len(info[1]) < MessageLimit.TEXT_LENGTH // 4:
      sql.set_user_me_info(user_id, info[1])
      if user_id in [777000, 1087968824]:
        await update.effective_message.reply_text(
            "Authorized...Information updated!"
        )
      elif user_id == bot.id:
        await update.effective_message.reply_text(
            "I have updated my info with the one you provided!"
        )
      else:
        await update.effective_message.reply_text("Information updated!")
    else:
      await message.reply_text(
          f"The info needs to be under {MessageLimit.TEXT_LENGTH // 4}"
          f" characters! You have {len(info[1])}."
      )


async def about_bio(update: Update, context: CallbackContext) -> None:
  bot, args = context.bot, context.args
  message = update.effective_message

  user_id = await extract_user(message, args)
  user = await bot.get_chat(user_id) if user_id else message.from_user
  if info := (await sql.get_user_bio(user.id)):
    await message.reply_text(
        f"*{user.first_name}*:\n{escape_markdown(info)}",
        parse_mode=ParseMode.MARKDOWN,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )

  elif update.effective_message.reply_to_message:
    username = user.first_name
    await message.reply_text(
        f"{username} hasn't had a message set about themselves yet!\nSet one"
        " using /setbio",
    )
  else:
    await message.reply_text(
        "You haven't had a bio set about yourself yet!",
    )


async def set_about_bio(update: Update, context: CallbackContext) -> None:
  message = update.effective_message
  sender_id = update.effective_user.id
  bot = context.bot

  if update.effective_message.reply_to_message:
    repl_message = message.reply_to_message
    user_id = repl_message.from_user.id

    if user_id == message.from_user.id:
      await message.reply_text(
          "Ha, you can't set your own bio! You're at the mercy of others"
          " here...",
      )
      return

    if user_id in [777000, 1087968824] and sender_id not in DEV_USERS:
      await update.effective_message.reply_text("You are not authorised")
      return

    if user_id == bot.id and sender_id not in DEV_USERS:
      await message.reply_text(
          "Erm... yeah, I only trust the Ackermans to set my bio.",
      )
      return

    text = message.text
    bio = text.split(
        None,
        1,
    )

    if len(bio) == 2:
      if len(bio[1]) < MessageLimit.TEXT_LENGTH // 4:
        sql.set_user_bio(user_id, bio[1])
        await message.reply_text(
            f"Updated {repl_message.from_user.first_name}'s bio!",
        )
      else:
        await message.reply_text(
            f"Bio needs to be under {MessageLimit.TEXT_LENGTH // 4}"
            f" characters! You tried to set {len(bio[1])}."
        )

  else:
    await message.reply_text("Reply to someone to set their bio!")


async def get_chat_info(chat, already=False):
  if not already:
    chat = await telethn.get_entity(chat)
  chat_id = chat.id
  username = chat.username
  title = chat.title
  type_ = type(chat).__name__
  is_scam = getattr(chat, "scam", False)
  description = getattr(chat, "about", None)
  members = getattr(chat, "participants_count", None)
  is_restricted = getattr(chat, "restricted", False)
  link = f"[Link](t.me/{username})" if username else None
  dc_id = chat.photo.dc_id if chat.photo else None
  photo_id = chat.photo.photo_id if chat.photo else None
  body = {
      "ID": chat_id,
      "DC": dc_id,
      "Type": type_,
      "Name": [title],
      "Username": [f"@{username}" if username else None],
      "Mention": [link],
      "Members": members,
      "Scam": is_scam,
      "Restricted": is_restricted,
      "Description": [description],
  }

  caption = section("Chat info", body)
  return [caption, photo_id]


@telethn.on(events.NewMessage(pattern=r"^[/.\?-]cinfo(?:\s+(.*))?$", incoming=True))
async def chat_info_func(event):
  try:
    args = event.text.split(None, 1)
    if len(args) > 2:
      return await event.reply("**Usage:** /cinfo <chat id/username>")

    chat = event.chat_id if len(args) == 1 else args[1]

    m = await event.reply("Processing...")

    info_caption, photo_id = await get_chat_info(chat)
    if not photo_id:
      return await m.edit(info_caption, link_preview=False)

    photo = await telethn.download_media(photo_id)
    await telethn.send_file(
        event.chat_id,
        file=photo,
        caption=info_caption,
        reply_to=event.reply_to_msg_id,
    )

    await m.delete()
    if photo and os.path.exists(photo):
      os.remove(photo)
  except Exception as e:
    await m.edit(str(e))


@telethn.on(events.NewMessage(pattern="^/gstat$"))
async def fk(m):
  lol = await m.client.send_message(m.chat_id, "Connecting To The Database")
  al = str((await ubot.get_messages(m.chat_id, limit=0)).total)
  ph = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterPhotos()
          )
      ).total
  )
  vi = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterVideo()
          )
      ).total
  )
  mu = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterMusic()
          )
      ).total
  )
  vo = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterVideo()
          )
      ).total
  )
  vv = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterRoundVideo()
          )
      ).total
  )
  do = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterDocument()
          )
      ).total
  )
  urls = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterUrl()
          )
      ).total
  )
  gifs = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterGif()
          )
      ).total
  )
  geos = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterGeo()
          )
      ).total
  )
  cont = str(
      (
          await ubot.get_messages(
              m.chat_id, limit=0, filter=InputMessagesFilterContacts()
          )
      ).total
  )
  await asyncio.sleep(1)
  await lol.edit(
      (
          "✉️ Total Messages: {}\n"
          + "🖼 Total Photos: {}\n"
          + "📹 Total Video Messages: {}\n"
          + "🎵 Total music Messages : {}\n"
          + "🎶 Total Audio: {}\n"
          + "🎥 Total Videos: {}\n"
          + "📂 Total Files: {}\n"
          + "🔗 Total Links: {}\n"
          + "🎞 Total GIF: {}\n"
          + "🗺 Total Geo Messages: {}\n"
          + "👭 Total Contact files: {}"
      ).format(al, ph, vi, mu, vo, vv, do, urls, gifs, geos, cont)
  )


async def __user_info__(user_id):
  raw_bio = await sql.get_user_bio(user_id)
  raw_me = await sql.get_user_me_info(user_id)
  bio = html.escape(raw_bio or "")
  me = html.escape(raw_me or "")
  result = ""
  if me:
    result += f"<b>About user:</b>\n{me}\n"
  if bio:
    result += f"<b>What others say:</b>\n{bio}\n"
  result = result.strip("\n")
  return result


__help__ = """
*ID:*
➛ /id*:* get the current group id. If used by replying to a message, gets that user's id.
➛ /gifid*:* reply to a gif to me to tell you its file ID.

*Self addded information:*
➛ /setme <text>*:* will set your info
➛ /me*:* will get your or another user's info.
Examples:
 `/setme I am a wolf.`
 `/me @username(defaults to yours if no user specified)`

*Information others add on you:*
➛ /bio*:* will get your or another user's bio. This cannot be set by yourself.
➛ /setbio <text>*:* while replying, will save another user's bio
Examples:
 `/bio @username(defaults to yours if not specified).`
 `/setbio This user is a wolf` (reply to the user)

*Overall Information about you:*
➛ /info*:* get information about a user.

*Remove Your Overall Information:*
➛ /gdpr: Deletes your information from the bot's database. Private chats only.

*◢ Intellivoid SpamProtection:*
➛ /spwinfo*:* SpamProtection Info

*json Detailed info:*
➛ /json*:* Get Detailed info about any message.

*Covid info:*
➛ /covid*:* Get Detailed info about Covid.

*ARQ Statistics:*
➛ /arq*:* ARQ API Stats.

*AFk:*
When marked as AFK, any mentions will be replied to with a message stating that you're not available!
➛ /afk <reason>*:* Mark yourself as AFK.
 - brb <reason>: Same as the afk command, but not a command.\n

*What is that health thingy?*
 Come and see [HP System explained](https://telegram.dog/Black_Knights_Union/33)

"""

RAJNI_PTB.add_handler(DisableAbleCommandHandler("setbio", set_about_bio))
RAJNI_PTB.add_handler(DisableAbleCommandHandler("bio", about_bio))
RAJNI_PTB.add_handler(DisableAbleCommandHandler("id", get_id))
RAJNI_PTB.add_handler(DisableAbleCommandHandler("gifid", gifid))
RAJNI_PTB.add_handler(DisableAbleCommandHandler("info", info))
RAJNI_PTB.add_handler(DisableAbleCommandHandler("setme", set_about_me))
RAJNI_PTB.add_handler(DisableAbleCommandHandler("me", about_me))

__mod_name__ = "Info & AFK"
__command_list__ = ["setbio", "bio", "setme", "me", "info"]