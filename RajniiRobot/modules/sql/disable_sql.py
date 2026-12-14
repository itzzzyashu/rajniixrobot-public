import threading

from sqlalchemy import Column, String, UnicodeText, distinct, func
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Disable(BASE):
  __tablename__ = "disabled_commands"
  chat_id = Column(String(32), primary_key=True)
  command = Column(UnicodeText, primary_key=True)

  def __init__(self, chat_id, command):
    self.chat_id = str(chat_id)
    self.command = command

  def __repr__(self):
    return f"Disabled cmd {self.command} in {self.chat_id}"


Disable.__table__.create(bind=engine, checkfirst=True)
DISABLE_INSERTION_LOCK = threading.RLock()

DISABLED = {}


def disable_command(chat_id, disable):
  cmd = str(disable).lower()
  chat_key = str(chat_id)
  with DISABLE_INSERTION_LOCK:
    try:
      disabled = SESSION.get(Disable, (chat_key, cmd))
      if not disabled:
        SESSION.add(Disable(chat_key, cmd))
        SESSION.commit()
        DISABLED.setdefault(chat_key, set()).add(cmd)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def enable_command(chat_id, enable):
  cmd = str(enable).lower()
  chat_key = str(chat_id)
  with DISABLE_INSERTION_LOCK:
    try:
      disabled = SESSION.get(Disable, (chat_key, cmd))
      if disabled:
        SESSION.delete(disabled)
        SESSION.commit()
        chat_set = DISABLED.get(chat_key)
        if chat_set and cmd in chat_set:
          chat_set.remove(cmd)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def is_command_disabled(chat_id, cmd):
  return str(cmd).lower() in DISABLED.get(str(chat_id), set())


def get_all_disabled(chat_id):
  return DISABLED.get(str(chat_id), set())


def num_chats():
  try:
    return SESSION.query(func.count(distinct(Disable.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_disabled():
  try:
    return SESSION.query(Disable).count()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  old_key = str(old_chat_id)
  new_key = str(new_chat_id)
  with DISABLE_INSERTION_LOCK:
    try:
      chats = SESSION.query(Disable).filter(Disable.chat_id == old_key).all()
      for chat in chats:
        chat.chat_id = new_key
        SESSION.add(chat)

      SESSION.commit()

      if old_key in DISABLED:
        DISABLED[new_key] = DISABLED.pop(old_key)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def __load_disabled_commands():
  try:
    all_chats = SESSION.query(Disable).all()
    for chat in all_chats:
      DISABLED.setdefault(chat.chat_id, set()).add(str(chat.command).lower())
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


__load_disabled_commands()