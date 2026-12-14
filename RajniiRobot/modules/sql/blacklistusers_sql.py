import threading

from sqlalchemy import Column, String, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class BlacklistUsers(BASE):
  __tablename__ = "blacklistusers"
  user_id = Column(String(32), primary_key=True)
  reason = Column(UnicodeText)

  def __init__(self, user_id, reason=None):
    self.user_id = str(user_id)
    self.reason = reason


BlacklistUsers.__table__.create(bind=engine, checkfirst=True)

BLACKLIST_LOCK = threading.RLock()
BLACKLIST_USERS = set()


def __load_blacklist_userid_list():
  global BLACKLIST_USERS
  try:
    loaded = set()
    for x in SESSION.query(BlacklistUsers).all():
      try:
        loaded.add(int(x.user_id))
      except (TypeError, ValueError):
        continue
    BLACKLIST_USERS = loaded
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def blacklist_user(user_id, reason=None):
  with BLACKLIST_LOCK:
    try:
      user_key = str(user_id)
      user = SESSION.get(BlacklistUsers, user_key)
      if not user:
        user = BlacklistUsers(user_key, reason)
      else:
        user.reason = reason

      SESSION.add(user)
      SESSION.commit()
      __load_blacklist_userid_list()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def unblacklist_user(user_id):
  with BLACKLIST_LOCK:
    try:
      user = SESSION.get(BlacklistUsers, str(user_id))
      if user:
        SESSION.delete(user)
      SESSION.commit()
      __load_blacklist_userid_list()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_reason(user_id):
  try:
    user = SESSION.get(BlacklistUsers, str(user_id))
    return user.reason if user and user.reason else ""
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def is_user_blacklisted(user_id):
  return user_id in BLACKLIST_USERS


__load_blacklist_userid_list()