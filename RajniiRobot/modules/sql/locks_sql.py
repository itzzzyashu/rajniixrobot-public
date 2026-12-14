import asyncio
import threading

from sqlalchemy import Boolean, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Permissions(BASE):
  __tablename__ = "permissions"
  chat_id = Column(String(32), primary_key=True)
  # Booleans are for "is this locked", _NOT_ "is this allowed"
  audio = Column(Boolean, default=False)
  voice = Column(Boolean, default=False)
  contact = Column(Boolean, default=False)
  video = Column(Boolean, default=False)
  document = Column(Boolean, default=False)
  photo = Column(Boolean, default=False)
  sticker = Column(Boolean, default=False)
  gif = Column(Boolean, default=False)
  url = Column(Boolean, default=False)
  bots = Column(Boolean, default=False)
  forward = Column(Boolean, default=False)
  game = Column(Boolean, default=False)
  location = Column(Boolean, default=False)
  rtl = Column(Boolean, default=False)
  button = Column(Boolean, default=False)
  egame = Column(Boolean, default=False)
  inline = Column(Boolean, default=False)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)
    self.audio = False
    self.voice = False
    self.contact = False
    self.video = False
    self.document = False
    self.photo = False
    self.sticker = False
    self.gif = False
    self.url = False
    self.bots = False
    self.forward = False
    self.game = False
    self.location = False
    self.rtl = False
    self.button = False
    self.egame = False
    self.inline = False

  def __repr__(self):
    return f"<Permissions for {self.chat_id}>"


class Restrictions(BASE):
  __tablename__ = "restrictions"
  chat_id = Column(String(32), primary_key=True)
  # Booleans are for "is this restricted", _NOT_ "is this allowed"
  messages = Column(Boolean, default=False)
  media = Column(Boolean, default=False)
  other = Column(Boolean, default=False)
  preview = Column(Boolean, default=False)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)
    self.messages = False
    self.media = False
    self.other = False
    self.preview = False

  def __repr__(self):
    return f"<Restrictions for {self.chat_id}>"


Permissions.__table__.create(bind=engine, checkfirst=True)
Restrictions.__table__.create(bind=engine, checkfirst=True)

PERM_LOCK = threading.RLock()
RESTR_LOCK = threading.RLock()


def init_permissions(chat_id, reset=False):
  with PERM_LOCK:
    try:
      chat_key = str(chat_id)
      curr_perm = SESSION.get(Permissions, chat_key)
      if reset and curr_perm:
        SESSION.delete(curr_perm)
        SESSION.flush()
      perm = Permissions(chat_key)
      SESSION.add(perm)
      SESSION.commit()
      return perm
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def init_restrictions(chat_id, reset=False):
  with RESTR_LOCK:
    try:
      chat_key = str(chat_id)
      curr_restr = SESSION.get(Restrictions, chat_key)
      if reset and curr_restr:
        SESSION.delete(curr_restr)
        SESSION.flush()
      restr = Restrictions(chat_key)
      SESSION.add(restr)
      SESSION.commit()
      return restr
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def update_lock(chat_id, lock_type, locked):
  with PERM_LOCK:
    try:
      chat_key = str(chat_id)
      curr_perm = SESSION.get(Permissions, chat_key)
      if not curr_perm:
        curr_perm = Permissions(chat_key)

      if lock_type == "audio":
        curr_perm.audio = locked
      elif lock_type == "voice":
        curr_perm.voice = locked
      elif lock_type == "contact":
        curr_perm.contact = locked
      elif lock_type == "video":
        curr_perm.video = locked
      elif lock_type == "document":
        curr_perm.document = locked
      elif lock_type == "photo":
        curr_perm.photo = locked
      elif lock_type == "sticker":
        curr_perm.sticker = locked
      elif lock_type == "gif":
        curr_perm.gif = locked
      elif lock_type == "url":
        curr_perm.url = locked
      elif lock_type == "bots":
        curr_perm.bots = locked
      elif lock_type == "forward":
        curr_perm.forward = locked
      elif lock_type == "game":
        curr_perm.game = locked
      elif lock_type == "location":
        curr_perm.location = locked
      elif lock_type == "rtl":
        curr_perm.rtl = locked
      elif lock_type == "button":
        curr_perm.button = locked
      elif lock_type == "egame":
        curr_perm.egame = locked
      elif lock_type == "inline":
        curr_perm.inline = locked

      SESSION.add(curr_perm)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def update_restriction(chat_id, restr_type, locked):
  with RESTR_LOCK:
    try:
      chat_key = str(chat_id)
      curr_restr = SESSION.get(Restrictions, chat_key)
      if not curr_restr:
        curr_restr = Restrictions(chat_key)

      if restr_type == "messages":
        curr_restr.messages = locked
      elif restr_type == "media":
        curr_restr.media = locked
      elif restr_type == "other":
        curr_restr.other = locked
      elif restr_type == "previews":
        curr_restr.preview = locked
      elif restr_type == "all":
        curr_restr.messages = locked
        curr_restr.media = locked
        curr_restr.other = locked
        curr_restr.preview = locked

      SESSION.add(curr_restr)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _is_locked_sync(chat_id, lock_type):
  try:
    curr_perm = SESSION.get(Permissions, str(chat_id))
    if not curr_perm:
      return False
    return bool(getattr(curr_perm, lock_type, False))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_locked(chat_id, lock_type):
  return await asyncio.to_thread(_is_locked_sync, chat_id, lock_type)


def _is_restr_locked_sync(chat_id, lock_type):
  try:
    curr_restr = SESSION.get(Restrictions, str(chat_id))
    if not curr_restr:
      return False
    if lock_type == "messages":
      return bool(curr_restr.messages)
    if lock_type == "media":
      return bool(curr_restr.media)
    if lock_type == "other":
      return bool(curr_restr.other)
    if lock_type == "previews":
      return bool(curr_restr.preview)
    if lock_type == "all":
      return bool(
          curr_restr.messages
          and curr_restr.media
          and curr_restr.other
          and curr_restr.preview
      )
    return False
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_restr_locked(chat_id, lock_type):
  return await asyncio.to_thread(_is_restr_locked_sync, chat_id, lock_type)


def _get_locks_sync(chat_id):
  try:
    return SESSION.get(Permissions, str(chat_id))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_locks(chat_id):
  return await asyncio.to_thread(_get_locks_sync, chat_id)


def _get_restr_sync(chat_id):
  try:
    return SESSION.get(Restrictions, str(chat_id))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_restr(chat_id):
  return await asyncio.to_thread(_get_restr_sync, chat_id)


def migrate_chat(old_chat_id, new_chat_id):
  with PERM_LOCK:
    try:
      perms = SESSION.get(Permissions, str(old_chat_id))
      if perms:
        perms.chat_id = str(new_chat_id)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()

  with RESTR_LOCK:
    try:
      rest = SESSION.get(Restrictions, str(old_chat_id))
      if rest:
        rest.chat_id = str(new_chat_id)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()