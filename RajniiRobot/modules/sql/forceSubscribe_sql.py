import asyncio
import threading

from sqlalchemy import Column, String
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm.exc import NoResultFound

from RajniiRobot.modules.sql import BASE, SESSION, engine


class forceSubscribe(BASE):
  __tablename__ = "forceSubscribe"
  chat_id = Column(String(32), primary_key=True)
  channel = Column(String)

  def __init__(self, chat_id, channel):
    self.chat_id = str(chat_id)
    self.channel = channel


forceSubscribe.__table__.create(bind=engine, checkfirst=True)
FS_LOCK = threading.RLock()


def _fs_settings_sync(chat_id):
  try:
    return (
        SESSION.query(forceSubscribe)
        .filter(forceSubscribe.chat_id == str(chat_id))
        .one()
    )
  except NoResultFound:
    return None
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def fs_settings(chat_id):
  return await asyncio.to_thread(_fs_settings_sync, chat_id)


def add_channel(chat_id, channel):
  with FS_LOCK:
    try:
      chat_key = str(chat_id)
      adder = SESSION.get(forceSubscribe, chat_key)
      if adder:
        adder.channel = channel
      else:
        adder = forceSubscribe(chat_key, channel)
      SESSION.add(adder)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def disapprove(chat_id):
  with FS_LOCK:
    try:
      rem = SESSION.get(forceSubscribe, str(chat_id))
      if rem:
        SESSION.delete(rem)
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()