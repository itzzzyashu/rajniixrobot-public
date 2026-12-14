import asyncio
import threading

from sqlalchemy import BIGINT, Column, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class UserInfo(BASE):
  __tablename__ = "userinfo"
  user_id = Column(BIGINT, primary_key=True)
  info = Column(UnicodeText)

  def __init__(self, user_id, info):
    self.user_id = user_id
    self.info = info

  def __repr__(self):
    return f"<User info {self.user_id}>"


class UserBio(BASE):
  __tablename__ = "userbio"
  user_id = Column(BIGINT, primary_key=True)
  bio = Column(UnicodeText)

  def __init__(self, user_id, bio):
    self.user_id = user_id
    self.bio = bio

  def __repr__(self):
    return f"<User bio {self.user_id}>"


UserInfo.__table__.create(bind=engine, checkfirst=True)
UserBio.__table__.create(bind=engine, checkfirst=True)

INSERTION_LOCK = threading.RLock()


def _get_me_info_sync(user_id):
  try:
    userinfo = SESSION.get(UserInfo, user_id)
    return userinfo.info if userinfo else None
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def _get_bio_sync(user_id):
  try:
    userbio = SESSION.get(UserBio, user_id)
    return userbio.bio if userbio else None
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_user_me_info(user_id):
  return await asyncio.to_thread(_get_me_info_sync, user_id)


def set_user_me_info(user_id, info):
  with INSERTION_LOCK:
    try:
      userinfo = SESSION.get(UserInfo, user_id)
      if userinfo:
        userinfo.info = info
      else:
        userinfo = UserInfo(user_id, info)
      SESSION.add(userinfo)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def get_user_bio(user_id):
  return await asyncio.to_thread(_get_bio_sync, user_id)


def set_user_bio(user_id, bio):
  with INSERTION_LOCK:
    try:
      userbio = SESSION.get(UserBio, user_id)
      if userbio:
        userbio.bio = bio
      else:
        userbio = UserBio(user_id, bio)
      SESSION.add(userbio)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()