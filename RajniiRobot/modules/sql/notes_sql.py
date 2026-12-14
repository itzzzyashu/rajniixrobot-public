import asyncio
import threading

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    UnicodeText,
    distinct,
    func,
)
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.helper_funcs.msg_types import Types
from RajniiRobot.modules.sql import BASE, SESSION, engine


class Notes(BASE):
  __tablename__ = "notes"
  chat_id = Column(String(32), primary_key=True)
  name = Column(UnicodeText, primary_key=True)
  value = Column(UnicodeText, nullable=False)
  file = Column(UnicodeText)
  is_reply = Column(Boolean, default=False)
  has_buttons = Column(Boolean, default=False)
  msgtype = Column(Integer, default=Types.BUTTON_TEXT.value)

  def __init__(self, chat_id, name, value, msgtype, file=None):
    self.chat_id = str(chat_id)
    self.name = name
    self.value = value
    self.msgtype = msgtype
    self.file = file

  def __repr__(self):
    return f"<Note {self.name}>"


class Buttons(BASE):
  __tablename__ = "note_urls"
  id = Column(Integer, primary_key=True, autoincrement=True)
  chat_id = Column(String(32), primary_key=True)
  note_name = Column(UnicodeText, primary_key=True)
  name = Column(UnicodeText, nullable=False)
  url = Column(UnicodeText, nullable=False)
  same_line = Column(Boolean, default=False)

  def __init__(self, chat_id, note_name, name, url, same_line=False):
    self.chat_id = str(chat_id)
    self.note_name = note_name
    self.name = name
    self.url = url
    self.same_line = same_line


Notes.__table__.create(bind=engine, checkfirst=True)
Buttons.__table__.create(bind=engine, checkfirst=True)

NOTES_INSERTION_LOCK = threading.RLock()
BUTTONS_INSERTION_LOCK = threading.RLock()


def add_note_to_db(
    chat_id, note_name, note_data, msgtype, buttons=None, file=None
):
  if not buttons:
    buttons = []

  chat_key = str(chat_id)
  with NOTES_INSERTION_LOCK:
    try:
      prev = SESSION.get(Notes, (chat_key, note_name))
      if prev:
        with BUTTONS_INSERTION_LOCK:
          prev_buttons = (
              SESSION.query(Buttons)
              .filter(Buttons.chat_id == chat_key, Buttons.note_name == note_name)
              .all()
          )
          for btn in prev_buttons:
            SESSION.delete(btn)
        SESSION.delete(prev)
      note = Notes(
          chat_key,
          note_name,
          note_data or "",
          msgtype=msgtype.value,
          file=file,
      )
      SESSION.add(note)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()

  for b_name, url, same_line in buttons:
    add_note_button_to_db(chat_key, note_name, b_name, url, same_line)


def _get_note_sync(chat_id, note_name):
  try:
    return (
        SESSION.query(Notes)
        .filter(
            func.lower(Notes.name) == str(note_name).lower(),
            Notes.chat_id == str(chat_id),
        )
        .first()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_note(chat_id, note_name):
  return await asyncio.to_thread(_get_note_sync, chat_id, note_name)


def _rm_note_sync(chat_id, note_name):
  chat_key = str(chat_id)
  with NOTES_INSERTION_LOCK:
    try:
      note = (
          SESSION.query(Notes)
          .filter(
              func.lower(Notes.name) == str(note_name).lower(),
              Notes.chat_id == chat_key,
          )
          .first()
      )
      if note:
        with BUTTONS_INSERTION_LOCK:
          buttons = (
              SESSION.query(Buttons)
              .filter(Buttons.chat_id == chat_key, Buttons.note_name == note.name)
              .all()
          )
          for btn in buttons:
            SESSION.delete(btn)

        SESSION.delete(note)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def rm_note(chat_id, note_name):
  return await asyncio.to_thread(_rm_note_sync, chat_id, note_name)


def _get_all_chat_notes_sync(chat_id):
  try:
    return (
        SESSION.query(Notes)
        .filter(Notes.chat_id == str(chat_id))
        .order_by(Notes.name.asc())
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_all_chat_notes(chat_id):
  return await asyncio.to_thread(_get_all_chat_notes_sync, chat_id)


def add_note_button_to_db(chat_id, note_name, b_name, url, same_line):
  with BUTTONS_INSERTION_LOCK:
    try:
      button = Buttons(str(chat_id), note_name, b_name, url, same_line)
      SESSION.add(button)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_buttons_sync(chat_id, note_name):
  try:
    return (
        SESSION.query(Buttons)
        .filter(Buttons.chat_id == str(chat_id), Buttons.note_name == note_name)
        .order_by(Buttons.id)
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_buttons(chat_id, note_name):
  return await asyncio.to_thread(_get_buttons_sync, chat_id, note_name)


def _num_notes_sync():
  try:
    return SESSION.query(Notes).count()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def num_notes():
  return await asyncio.to_thread(_num_notes_sync)


def _num_chats_sync():
  try:
    return SESSION.query(func.count(distinct(Notes.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def num_chats():
  return await asyncio.to_thread(_num_chats_sync)


def migrate_chat(old_chat_id, new_chat_id):
  old_key = str(old_chat_id)
  new_key = str(new_chat_id)
  with NOTES_INSERTION_LOCK:
    try:
      chat_notes = (
          SESSION.query(Notes).filter(Notes.chat_id == old_key).all()
      )
      for note in chat_notes:
        note.chat_id = new_key

      with BUTTONS_INSERTION_LOCK:
        chat_buttons = (
            SESSION.query(Buttons).filter(Buttons.chat_id == old_key).all()
        )
        for btn in chat_buttons:
          btn.chat_id = new_key

      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()