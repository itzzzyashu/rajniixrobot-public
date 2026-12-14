import asyncio
import threading

from sqlalchemy import Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class NSFWChats(BASE):
  __tablename__ = "nsfw_chats"
  chat_id = Column(String(32), primary_key=True)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)


NSFWChats.__table__.create(bind=engine, checkfirst=True)
INSERTION_LOCK = threading.RLock()


def _is_nsfw_sync(chat_id):
  try:
    return bool(SESSION.get(NSFWChats, str(chat_id)))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_nsfw(chat_id):
  return await asyncio.to_thread(_is_nsfw_sync, chat_id)


def set_nsfw(chat_id):
  with INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      nsfwchat = SESSION.get(NSFWChats, chat_key)
      if not nsfwchat:
        SESSION.add(NSFWChats(chat_key))
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rem_nsfw(chat_id):
  with INSERTION_LOCK:
    try:
      nsfwchat = SESSION.get(NSFWChats, str(chat_id))
      if nsfwchat:
        SESSION.delete(nsfwchat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_all_nsfw_chats_sync():
  try:
    return SESSION.query(NSFWChats.chat_id).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_all_nsfw_chats():
  return await asyncio.to_thread(_get_all_nsfw_chats_sync)