import threading

from sqlalchemy import BIGINT, Boolean, Column, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class AFK(BASE):
  __tablename__ = "afk_users"

  user_id = Column(BIGINT, primary_key=True)
  is_afk = Column(Boolean)
  reason = Column(UnicodeText)

  def __init__(self, user_id, reason="", is_afk=True):
    self.user_id = user_id
    self.reason = reason
    self.is_afk = is_afk

  def __repr__(self):
    return f"afk_status for {self.user_id}"


AFK.__table__.create(bind=engine, checkfirst=True)
INSERTION_LOCK = threading.RLock()

AFK_USERS = {}


def is_afk(user_id):
  return user_id in AFK_USERS


def check_afk_status(user_id):
  try:
    return SESSION.get(AFK, user_id)
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def set_afk(user_id, reason=""):
  with INSERTION_LOCK:
    try:
      curr = SESSION.get(AFK, user_id)
      if not curr:
        curr = AFK(user_id, reason, True)
      else:
        curr.is_afk = True
        curr.reason = reason

      SESSION.add(curr)
      SESSION.commit()
      AFK_USERS[user_id] = reason
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rm_afk(user_id):
  with INSERTION_LOCK:
    try:
      curr = SESSION.get(AFK, user_id)
      if curr:
        SESSION.delete(curr)
        SESSION.commit()
        AFK_USERS.pop(user_id, None)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def toggle_afk(user_id, reason=""):
  with INSERTION_LOCK:
    try:
      curr = SESSION.get(AFK, user_id)
      if not curr:
        curr = AFK(user_id, reason, True)
      else:
        curr.is_afk = not curr.is_afk
        if reason:
          curr.reason = reason

      SESSION.add(curr)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def __load_afk_users():
  global AFK_USERS
  try:
    all_afk = SESSION.query(AFK).all()
    AFK_USERS = {
        user.user_id: user.reason for user in all_afk if user.is_afk
    }
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


__load_afk_users()