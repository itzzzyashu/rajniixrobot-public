import asyncio
import threading

from sqlalchemy import Boolean, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class PrivateNotes(BASE):
  __tablename__ = "private_notes"
  chat_id = Column(String(32), primary_key=True)
  setting = Column(Boolean, default=False)

  def __init__(self, chat_id, setting):
    self.chat_id = str(chat_id)
    self.setting = bool(setting)


PrivateNotes.__table__.create(bind=engine, checkfirst=True)

PRIVATE_NOTES_INSERTION_LOCK = threading.RLock()


def _get_private_notes_sync(chat_id) -> bool:
  try:
    private_notes = SESSION.get(PrivateNotes, str(chat_id))
    return bool(private_notes.setting) if private_notes else False
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_private_notes(chat_id) -> bool:
  return await asyncio.to_thread(_get_private_notes_sync, chat_id)


def set_private_notes(chat_id, setting: bool):
  with PRIVATE_NOTES_INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      private_notes = SESSION.get(PrivateNotes, chat_key)
      if not private_notes:
        private_notes = PrivateNotes(chat_key, bool(setting))
      else:
        private_notes.setting = bool(setting)
      SESSION.add(private_notes)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with PRIVATE_NOTES_INSERTION_LOCK:
    try:
      chat_filters = (
          SESSION.query(PrivateNotes)
          .filter(PrivateNotes.chat_id == str(old_chat_id))
          .all()
      )
      for filt in chat_filters:
        filt.chat_id = str(new_chat_id)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()