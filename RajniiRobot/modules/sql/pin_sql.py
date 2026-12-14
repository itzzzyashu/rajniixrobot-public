import asyncio
import threading

from sqlalchemy import Boolean, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class CleanLinked(BASE):
  __tablename__ = "clean_linked"
  chat_id = Column(String(32), primary_key=True)
  status = Column(Boolean, default=False)

  def __init__(self, chat_id, status):
    self.chat_id = str(chat_id)
    self.status = bool(status)


class AntiChannelPin(BASE):
  __tablename__ = "anti_channelpin"
  chat_id = Column(String(32), primary_key=True)
  status = Column(Boolean, default=False)

  def __init__(self, chat_id, status):
    self.chat_id = str(chat_id)
    self.status = bool(status)


CleanLinked.__table__.create(bind=engine, checkfirst=True)
AntiChannelPin.__table__.create(bind=engine, checkfirst=True)

CLEANLINKED_LOCK = threading.RLock()
ANTICHANNELPIN_LOCK = threading.RLock()


def _get_clean_linked_sync(chat_id):
  try:
    result_obj = SESSION.get(CleanLinked, str(chat_id))
    return bool(result_obj.status) if result_obj else False
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def getCleanLinked(chat_id):
  return await asyncio.to_thread(_get_clean_linked_sync, chat_id)


def setCleanLinked(chat_id, status):
  with CLEANLINKED_LOCK:
    try:
      chat_key = str(chat_id)
      obj = SESSION.get(CleanLinked, chat_key)
      if obj:
        obj.status = bool(status)
      else:
        obj = CleanLinked(chat_key, bool(status))
      SESSION.add(obj)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_anti_channel_pin_sync(chat_id):
  try:
    result_obj = SESSION.get(AntiChannelPin, str(chat_id))
    return bool(result_obj.status) if result_obj else False
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def getAntiChannelPin(chat_id):
  return await asyncio.to_thread(_get_anti_channel_pin_sync, chat_id)


def setAntiChannelPin(chat_id, status):
  with ANTICHANNELPIN_LOCK:
    try:
      chat_key = str(chat_id)
      obj = SESSION.get(AntiChannelPin, chat_key)
      if obj:
        obj.status = bool(status)
      else:
        obj = AntiChannelPin(chat_key, bool(status))
      SESSION.add(obj)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()