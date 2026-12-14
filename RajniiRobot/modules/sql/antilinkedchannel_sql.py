import threading

from sqlalchemy import Boolean, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class AntiLinkedChannelSettings(BASE):
  __tablename__ = "anti_linked_channel_settings"

  chat_id = Column(String(32), primary_key=True)
  setting = Column(Boolean, default=False, nullable=False)

  def __init__(self, chat_id: int, disabled: bool):
    self.chat_id = str(chat_id)
    self.setting = disabled

  def __repr__(self):
    return f"<Antilinked setting {self.chat_id} ({self.setting})>"


class AntiPinChannelSettings(BASE):
  __tablename__ = "anti_pin_channel_settings"

  chat_id = Column(String(32), primary_key=True)
  setting = Column(Boolean, default=False, nullable=False)

  def __init__(self, chat_id: int, disabled: bool):
    self.chat_id = str(chat_id)
    self.setting = disabled

  def __repr__(self):
    return f"<Antipin setting {self.chat_id} ({self.setting})>"


AntiLinkedChannelSettings.__table__.create(bind=engine, checkfirst=True)
ANTI_LINKED_CHANNEL_SETTING_LOCK = threading.RLock()

AntiPinChannelSettings.__table__.create(bind=engine, checkfirst=True)
ANTI_PIN_CHANNEL_SETTING_LOCK = threading.RLock()


def enable_linked(chat_id: int):
  with ANTI_LINKED_CHANNEL_SETTING_LOCK:
    try:
      chat_key = str(chat_id)
      chat = SESSION.get(AntiLinkedChannelSettings, chat_key)
      if not chat:
        chat = AntiLinkedChannelSettings(chat_key, True)
      else:
        chat.setting = True
      SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def enable_pin(chat_id: int):
  with ANTI_PIN_CHANNEL_SETTING_LOCK:
    try:
      chat_key = str(chat_id)
      chat = SESSION.get(AntiPinChannelSettings, chat_key)
      if not chat:
        chat = AntiPinChannelSettings(chat_key, True)
      else:
        chat.setting = True
      SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def disable_linked(chat_id: int):
  with ANTI_LINKED_CHANNEL_SETTING_LOCK:
    try:
      chat_key = str(chat_id)
      chat = SESSION.get(AntiLinkedChannelSettings, chat_key)
      if not chat:
        chat = AntiLinkedChannelSettings(chat_key, False)
      else:
        chat.setting = False
      SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def disable_pin(chat_id: int):
  with ANTI_PIN_CHANNEL_SETTING_LOCK:
    try:
      chat_key = str(chat_id)
      chat = SESSION.get(AntiPinChannelSettings, chat_key)
      if not chat:
        chat = AntiPinChannelSettings(chat_key, False)
      else:
        chat.setting = False
      SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def status_linked(chat_id: int) -> bool:
  with ANTI_LINKED_CHANNEL_SETTING_LOCK:
    try:
      d = SESSION.get(AntiLinkedChannelSettings, str(chat_id))
      return bool(d.setting) if d else False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def status_pin(chat_id: int) -> bool:
  with ANTI_PIN_CHANNEL_SETTING_LOCK:
    try:
      d = SESSION.get(AntiPinChannelSettings, str(chat_id))
      return bool(d.setting) if d else False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with ANTI_LINKED_CHANNEL_SETTING_LOCK:
    try:
      chat = SESSION.get(AntiLinkedChannelSettings, str(old_chat_id))
      if chat:
        chat.chat_id = str(new_chat_id)
        SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()

  with ANTI_PIN_CHANNEL_SETTING_LOCK:
    try:
      chat = SESSION.get(AntiPinChannelSettings, str(old_chat_id))
      if chat:
        chat.chat_id = str(new_chat_id)
        SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()