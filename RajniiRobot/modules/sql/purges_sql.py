import asyncio
import threading

from sqlalchemy import Column, Integer, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Purges(BASE):
  __tablename__ = "purges"
  chat_id = Column(String(32), primary_key=True)
  message_from = Column(Integer, primary_key=True)

  def __init__(self, chat_id, message_from):
    self.chat_id = str(chat_id)
    self.message_from = message_from

  def __repr__(self):
    return f"<Purges {self.chat_id}>"


Purges.__table__.create(bind=engine, checkfirst=True)

PURGES_INSERTION_LOCK = threading.RLock()


def purgefrom(chat_id, message_from):
  with PURGES_INSERTION_LOCK:
    try:
      note = Purges(str(chat_id), message_from)
      SESSION.merge(note)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _is_purgefrom_sync(chat_id, message_from):
  try:
    return SESSION.get(Purges, (str(chat_id), message_from))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_purgefrom(chat_id, message_from):
  return await asyncio.to_thread(_is_purgefrom_sync, chat_id, message_from)


def _clear_purgefrom_sync(chat_id, message_from):
  with PURGES_INSERTION_LOCK:
    try:
      note = SESSION.get(Purges, (str(chat_id), message_from))
      if note:
        SESSION.delete(note)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def clear_purgefrom(chat_id, message_from):
  return await asyncio.to_thread(_clear_purgefrom_sync, chat_id, message_from)


def _show_purgefrom_sync(chat_id):
  try:
    return (
        SESSION.query(Purges)
        .filter(Purges.chat_id == str(chat_id))
        .order_by(Purges.message_from.asc())
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def show_purgefrom(chat_id):
  return await asyncio.to_thread(_show_purgefrom_sync, chat_id)