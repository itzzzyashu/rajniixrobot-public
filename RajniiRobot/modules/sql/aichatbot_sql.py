import asyncio
import threading

from sqlalchemy import Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class AIChatBotChats(BASE):
  __tablename__ = "AiChatBotChats"
  chat_id = Column(String(32), primary_key=True)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)


AIChatBotChats.__table__.create(bind=engine, checkfirst=True)
INSERTION_LOCK = threading.RLock()


def _is_aichatbot_enabled_sync(chat_id):
  try:
    chat = SESSION.get(AIChatBotChats, str(chat_id))
    return bool(chat)
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_aichatbot_enabled(chat_id):
  return await asyncio.to_thread(_is_aichatbot_enabled_sync, chat_id)


def add_aichatbot(chat_id):
  with INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      aichat = SESSION.get(AIChatBotChats, chat_key)
      if not aichat:
        aichat = AIChatBotChats(chat_key)
        SESSION.add(aichat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rem_aichatbot(chat_id):
  with INSERTION_LOCK:
    try:
      aichat = SESSION.get(AIChatBotChats, str(chat_id))
      if aichat:
        SESSION.delete(aichat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_all_aichatbot_chats_sync():
  try:
    return SESSION.query(AIChatBotChats.chat_id).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_all_aichatbot_chats():
  return await asyncio.to_thread(_get_all_aichatbot_chats_sync)