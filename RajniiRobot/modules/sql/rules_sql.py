import asyncio
import threading

from sqlalchemy import Column, String, UnicodeText, distinct, func
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Rules(BASE):
  __tablename__ = "rules"
  chat_id = Column(String(32), primary_key=True)
  rules = Column(UnicodeText, default="")

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)

  def __repr__(self):
    return f"<Chat {self.chat_id} rules: {self.rules}>"


Rules.__table__.create(bind=engine, checkfirst=True)

INSERTION_LOCK = threading.RLock()


def set_rules(chat_id, rules_text):
  with INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      rules = SESSION.get(Rules, chat_key)
      if not rules:
        rules = Rules(chat_key)
      rules.rules = rules_text

      SESSION.add(rules)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_rules_sync(chat_id):
  try:
    rules = SESSION.get(Rules, str(chat_id))
    return rules.rules if rules else ""
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_rules(chat_id):
  return await asyncio.to_thread(_get_rules_sync, chat_id)


def _num_chats_sync():
  try:
    return SESSION.query(func.count(distinct(Rules.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def num_chats():
  return await asyncio.to_thread(_num_chats_sync)


def migrate_chat(old_chat_id, new_chat_id):
  with INSERTION_LOCK:
    try:
      chat = SESSION.get(Rules, str(old_chat_id))
      if chat:
        chat.chat_id = str(new_chat_id)
        SESSION.add(chat)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()