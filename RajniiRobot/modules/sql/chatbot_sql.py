import asyncio
import threading

from sqlalchemy import Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class ChatbotChats(BASE):
  __tablename__ = "chatbot_chats"
  chat_id = Column(String(32), primary_key=True)
  ses_id = Column(String(70))
  expires = Column(String(15))

  def __init__(self, chat_id, ses_id, expires):
    self.chat_id = str(chat_id)
    self.ses_id = ses_id
    self.expires = expires


ChatbotChats.__table__.create(bind=engine, checkfirst=True)

INSERTION_LOCK = threading.RLock()


def _is_chat_sync(chat_id):
  try:
    return bool(SESSION.get(ChatbotChats, str(chat_id)))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_chat(chat_id):
  return await asyncio.to_thread(_is_chat_sync, chat_id)


def set_ses(chat_id, ses_id, expires):
  with INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      autochat = SESSION.get(ChatbotChats, chat_key)
      if not autochat:
        autochat = ChatbotChats(chat_key, str(ses_id), str(expires))
      else:
        autochat.ses_id = str(ses_id)
        autochat.expires = str(expires)

      SESSION.add(autochat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_ses_sync(chat_id):
  try:
    autochat = SESSION.get(ChatbotChats, str(chat_id))
    if autochat:
      return str(autochat.ses_id), str(autochat.expires)
    return "", ""
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_ses(chat_id):
  return await asyncio.to_thread(_get_ses_sync, chat_id)


def rem_chat(chat_id):
  with INSERTION_LOCK:
    try:
      autochat = SESSION.get(ChatbotChats, str(chat_id))
      if autochat:
        SESSION.delete(autochat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_all_chats_sync():
  try:
    return SESSION.query(ChatbotChats.chat_id).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_all_chats():
  return await asyncio.to_thread(_get_all_chats_sync)