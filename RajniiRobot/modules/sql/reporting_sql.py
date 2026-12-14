import asyncio
import threading
from typing import Union

from sqlalchemy import BIGINT, Boolean, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class ReportingUserSettings(BASE):
  __tablename__ = "user_report_settings"
  user_id = Column(BIGINT, primary_key=True)
  should_report = Column(Boolean, default=True)

  def __init__(self, user_id):
    self.user_id = user_id

  def __repr__(self):
    return f"<User report settings ({self.user_id})>"


class ReportingChatSettings(BASE):
  __tablename__ = "chat_report_settings"
  chat_id = Column(String(32), primary_key=True)
  should_report = Column(Boolean, default=True)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)

  def __repr__(self):
    return f"<Chat report settings ({self.chat_id})>"


ReportingUserSettings.__table__.create(bind=engine, checkfirst=True)
ReportingChatSettings.__table__.create(bind=engine, checkfirst=True)

CHAT_LOCK = threading.RLock()
USER_LOCK = threading.RLock()


def _chat_should_report_sync(chat_id: Union[str, int]) -> bool:
  try:
    chat_setting = SESSION.get(ReportingChatSettings, str(chat_id))
    return bool(chat_setting.should_report) if chat_setting else False
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def chat_should_report(chat_id: Union[str, int]) -> bool:
  return await asyncio.to_thread(_chat_should_report_sync, chat_id)


def _user_should_report_sync(user_id: int) -> bool:
  try:
    user_setting = SESSION.get(ReportingUserSettings, user_id)
    return bool(user_setting.should_report) if user_setting else True
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def user_should_report(user_id: int) -> bool:
  return await asyncio.to_thread(_user_should_report_sync, user_id)


def set_chat_setting(chat_id: Union[int, str], setting: bool):
  with CHAT_LOCK:
    try:
      chat_key = str(chat_id)
      chat_setting = SESSION.get(ReportingChatSettings, chat_key)
      if not chat_setting:
        chat_setting = ReportingChatSettings(chat_key)

      chat_setting.should_report = bool(setting)
      SESSION.add(chat_setting)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def set_user_setting(user_id: int, setting: bool):
  with USER_LOCK:
    try:
      user_setting = SESSION.get(ReportingUserSettings, user_id)
      if not user_setting:
        user_setting = ReportingUserSettings(user_id)

      user_setting.should_report = bool(setting)
      SESSION.add(user_setting)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with CHAT_LOCK:
    try:
      chat_notes = (
          SESSION.query(ReportingChatSettings)
          .filter(ReportingChatSettings.chat_id == str(old_chat_id))
          .all()
      )
      for note in chat_notes:
        note.chat_id = str(new_chat_id)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()