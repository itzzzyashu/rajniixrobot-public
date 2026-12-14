import threading

from sqlalchemy import Boolean, Column, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class CleanerBlueTextChatSettings(BASE):
  __tablename__ = "cleaner_bluetext_chat_setting"
  chat_id = Column(UnicodeText, primary_key=True)
  is_enable = Column(Boolean, default=False)

  def __init__(self, chat_id, is_enable):
    self.chat_id = str(chat_id)
    self.is_enable = is_enable

  def __repr__(self):
    return f"clean blue text for {self.chat_id}"


class CleanerBlueTextChat(BASE):
  __tablename__ = "cleaner_bluetext_chat_ignore_commands"
  chat_id = Column(UnicodeText, primary_key=True)
  command = Column(UnicodeText, primary_key=True)

  def __init__(self, chat_id, command):
    self.chat_id = str(chat_id)
    self.command = command


class CleanerBlueTextGlobal(BASE):
  __tablename__ = "cleaner_bluetext_global_ignore_commands"
  command = Column(UnicodeText, primary_key=True)

  def __init__(self, command):
    self.command = command


CleanerBlueTextChatSettings.__table__.create(bind=engine, checkfirst=True)
CleanerBlueTextChat.__table__.create(bind=engine, checkfirst=True)
CleanerBlueTextGlobal.__table__.create(bind=engine, checkfirst=True)

CLEANER_CHAT_SETTINGS = threading.RLock()
CLEANER_CHAT_LOCK = threading.RLock()
CLEANER_GLOBAL_LOCK = threading.RLock()

CLEANER_CHATS = {}
GLOBAL_IGNORE_COMMANDS = set()


def set_cleanbt(chat_id, is_enable):
  with CLEANER_CHAT_SETTINGS:
    chat_key = str(chat_id)
    try:
      curr = SESSION.get(CleanerBlueTextChatSettings, chat_key)
      if curr:
        curr.is_enable = bool(is_enable)
      else:
        curr = CleanerBlueTextChatSettings(chat_key, bool(is_enable))

      SESSION.add(curr)
      SESSION.commit()

      CLEANER_CHATS.setdefault(
          chat_key,
          {
              "setting": False,
              "commands": set(),
          },
      )["setting"] = bool(is_enable)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def chat_ignore_command(chat_id, ignore):
  ignore = ignore.lower()
  chat_key = str(chat_id)
  with CLEANER_CHAT_LOCK:
    try:
      ignored = SESSION.get(CleanerBlueTextChat, (chat_key, ignore))
      if not ignored:
        SESSION.add(CleanerBlueTextChat(chat_key, ignore))
        SESSION.commit()
        CLEANER_CHATS.setdefault(
            chat_key,
            {
                "setting": False,
                "commands": set(),
            },
        )["commands"].add(ignore)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def chat_unignore_command(chat_id, unignore):
  unignore = unignore.lower()
  chat_key = str(chat_id)
  with CLEANER_CHAT_LOCK:
    try:
      unignored = SESSION.get(CleanerBlueTextChat, (chat_key, unignore))
      if unignored:
        SESSION.delete(unignored)
        SESSION.commit()
        chat_entry = CLEANER_CHATS.get(chat_key)
        if chat_entry and unignore in chat_entry["commands"]:
          chat_entry["commands"].remove(unignore)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def global_ignore_command(command):
  command = command.lower()
  with CLEANER_GLOBAL_LOCK:
    try:
      ignored = SESSION.get(CleanerBlueTextGlobal, command)
      if not ignored:
        SESSION.add(CleanerBlueTextGlobal(command))
        SESSION.commit()
        GLOBAL_IGNORE_COMMANDS.add(command)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def global_unignore_command(command):
  command = command.lower()
  with CLEANER_GLOBAL_LOCK:
    try:
      unignored = SESSION.get(CleanerBlueTextGlobal, command)
      if unignored:
        SESSION.delete(unignored)
        SESSION.commit()
        GLOBAL_IGNORE_COMMANDS.discard(command)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def is_command_ignored(chat_id, command):
  cmd = command.lower()
  if cmd in GLOBAL_IGNORE_COMMANDS:
    return True

  chat_entry = CLEANER_CHATS.get(str(chat_id))
  if chat_entry and cmd in chat_entry.get("commands", set()):
    return True

  return False


def is_enabled(chat_id):
  chat_entry = CLEANER_CHATS.get(str(chat_id))
  if chat_entry:
    return bool(chat_entry.get("setting", False))
  return False


def get_all_ignored(chat_id):
  chat_entry = CLEANER_CHATS.get(str(chat_id))
  local_ignore_commands = (
      chat_entry.get("commands", set()) if chat_entry else set()
  )
  return GLOBAL_IGNORE_COMMANDS, local_ignore_commands


def __load_cleaner_list():
  global GLOBAL_IGNORE_COMMANDS

  try:
    GLOBAL_IGNORE_COMMANDS = {
        x.command for x in SESSION.query(CleanerBlueTextGlobal).all()
    }

    for x in SESSION.query(CleanerBlueTextChatSettings).all():
      CLEANER_CHATS.setdefault(
          x.chat_id,
          {
              "setting": False,
              "commands": set(),
          },
      )["setting"] = bool(x.is_enable)

    for x in SESSION.query(CleanerBlueTextChat).all():
      CLEANER_CHATS.setdefault(
          x.chat_id,
          {
              "setting": False,
              "commands": set(),
          },
      )["commands"].add(x.command)
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


__load_cleaner_list()