import asyncio
import threading

from sqlalchemy import Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Nsfwatch(BASE):
  __tablename__ = "nsfwatch"
  chat_id = Column(String(32), primary_key=True)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)


Nsfwatch.__table__.create(bind=engine, checkfirst=True)
NSFWATCH_LOCK = threading.RLock()


def add_nsfwatch(chat_id: str):
  with NSFWATCH_LOCK:
    try:
      chat_key = str(chat_id)
      if not SESSION.get(Nsfwatch, chat_key):
        SESSION.add(Nsfwatch(chat_key))
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rmnsfwatch(chat_id: str):
  with NSFWATCH_LOCK:
    try:
      nsfwm = SESSION.get(Nsfwatch, str(chat_id))
      if nsfwm:
        SESSION.delete(nsfwm)
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_all_nsfw_enabled_chat_sync():
  try:
    return SESSION.query(Nsfwatch).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_all_nsfw_enabled_chat():
  return await asyncio.to_thread(_get_all_nsfw_enabled_chat_sync)


def _is_nsfwatch_indb_sync(chat_id: str):
  try:
    s__ = SESSION.get(Nsfwatch, str(chat_id))
    return str(s__.chat_id) if s__ else None
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_nsfwatch_indb(chat_id: str):
  return await asyncio.to_thread(_is_nsfwatch_indb_sync, chat_id)