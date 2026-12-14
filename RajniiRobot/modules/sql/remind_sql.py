import threading
import time

from sqlalchemy import BigInteger, Column, Integer, String, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Reminds(BASE):
  __tablename__ = "reminds"
  chat_id = Column(String(32), primary_key=True)
  time_seconds = Column(Integer, primary_key=True)
  remind_message = Column(UnicodeText, default="")
  user_id = Column(BigInteger, default=0)

  def __init__(self, chat_id, time_seconds):
    self.chat_id = str(chat_id)
    self.time_seconds = int(time_seconds)

  def __repr__(self):
    return f"<remind in {self.chat_id} for time {self.time_seconds}>"


Reminds.__table__.create(bind=engine, checkfirst=True)

INSERTION_LOCK = threading.RLock()

REMINDERS = {}


def set_remind(chat_id, time_sec, remind_message, user_id):
  with INSERTION_LOCK:
    cid = str(chat_id)
    ts = int(time_sec)
    try:
      reminds = SESSION.get(Reminds, (cid, ts))
      if not reminds:
        reminds = Reminds(cid, ts)
      reminds.remind_message = remind_message
      reminds.user_id = user_id
      SESSION.add(reminds)
      SESSION.commit()
      REMINDERS.setdefault(ts, []).append({
          "chat_id": cid,
          "message": remind_message,
          "user_id": user_id,
      })
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rem_remind(chat_id, time_sec, remind_message, user_id):
  with INSERTION_LOCK:
    cid = str(chat_id)
    ts = int(time_sec)
    try:
      reminds = SESSION.get(Reminds, (cid, ts))
      if reminds:
        SESSION.delete(reminds)
        SESSION.commit()
        entry = {
            "chat_id": cid,
            "message": remind_message,
            "user_id": user_id,
        }
        if entry in REMINDERS.get(ts, []):
          REMINDERS[ts].remove(entry)
        if not REMINDERS.get(ts):
          REMINDERS.pop(ts, None)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_remind_in_chat(chat_id, timestamp):
  try:
    return (
        SESSION.query(Reminds)
        .filter(
            Reminds.chat_id == str(chat_id),
            Reminds.time_seconds == int(timestamp),
        )
        .first()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_reminds_in_chat(chat_id):
  try:
    return (
        SESSION.query(Reminds).filter(Reminds.chat_id == str(chat_id)).count()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def get_reminds_in_chat(chat_id):
  try:
    return (
        SESSION.query(Reminds)
        .filter(Reminds.chat_id == str(chat_id))
        .order_by(Reminds.time_seconds.asc())
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def __get_all_reminds():
  now_ts = round(time.time())
  try:
    chats = SESSION.query(Reminds).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()

  for chat in chats:
    if (chat.time_seconds <= now_ts) or chat.user_id == 0:
      try:
        rem_remind(
            chat.chat_id,
            chat.time_seconds,
            chat.remind_message,
            chat.user_id,
        )
      except SQLAlchemyError:
        pass
      continue
    REMINDERS.setdefault(chat.time_seconds, []).append({
        "chat_id": chat.chat_id,
        "message": chat.remind_message,
        "user_id": chat.user_id,
    })


__get_all_reminds()