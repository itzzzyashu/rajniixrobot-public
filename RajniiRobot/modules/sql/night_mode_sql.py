import asyncio
import threading

from sqlalchemy import Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Nightmode(BASE):
  __tablename__ = "nightmode"
  chat_id = Column(String(32), primary_key=True)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)


Nightmode.__table__.create(bind=engine, checkfirst=True)
NIGHTMODE_LOCK = threading.RLock()


def add_nightmode(chat_id: str):
  with NIGHTMODE_LOCK:
    try:
      chat_key = str(chat_id)
      if not SESSION.get(Nightmode, chat_key):
        SESSION.add(Nightmode(chat_key))
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rmnightmode(chat_id: str):
  with NIGHTMODE_LOCK:
    try:
      rmnightmoddy = SESSION.get(Nightmode, str(chat_id))
      if rmnightmoddy:
        SESSION.delete(rmnightmoddy)
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_all_chat_id_sync():
  try:
    return SESSION.query(Nightmode).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_all_chat_id():
  return await asyncio.to_thread(_get_all_chat_id_sync)


def _is_nightmode_indb_sync(chat_id: str):
  try:
    s__ = SESSION.get(Nightmode, str(chat_id))
    return str(s__.chat_id) if s__ else None
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_nightmode_indb(chat_id: str):
  return await asyncio.to_thread(_is_nightmode_indb_sync, chat_id)