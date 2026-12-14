import threading

from sqlalchemy import Boolean, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class AntiChannelSettings(BASE):
  __tablename__ = "anti_channel_settings"

  chat_id = Column(String(32), primary_key=True)
  setting = Column(Boolean, default=False, nullable=False)

  def __init__(self, chat_id: int, disabled: bool):
    self.chat_id = str(chat_id)
    self.setting = disabled

  def __repr__(self):
    return f"<AntiChannel setting {self.chat_id} ({self.setting})>"


AntiChannelSettings.__table__.create(bind=engine, checkfirst=True)
ANTICHANNEL_SETTING_LOCK = threading.RLock()


def enable_antichannel(chat_id: int):
  with ANTICHANNEL_SETTING_LOCK:
    try:
      chat_key = str(chat_id)
      chat = SESSION.get(AntiChannelSettings, chat_key)
      if not chat:
        chat = AntiChannelSettings(chat_key, True)
      else:
        chat.setting = True
      SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def disable_antichannel(chat_id: int):
  with ANTICHANNEL_SETTING_LOCK:
    try:
      chat_key = str(chat_id)
      chat = SESSION.get(AntiChannelSettings, chat_key)
      if not chat:
        chat = AntiChannelSettings(chat_key, False)
      else:
        chat.setting = False
      SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def antichannel_status(chat_id: int) -> bool:
  with ANTICHANNEL_SETTING_LOCK:
    try:
      d = SESSION.get(AntiChannelSettings, str(chat_id))
      return bool(d.setting) if d else False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with ANTICHANNEL_SETTING_LOCK:
    try:
      if chat := SESSION.get(AntiChannelSettings, str(old_chat_id)):
        chat.chat_id = str(new_chat_id)
        SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()