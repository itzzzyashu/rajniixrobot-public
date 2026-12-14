import asyncio
import threading

from sqlalchemy import Column, Integer, String, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class GitHub(BASE):
  __tablename__ = "github"
  chat_id = Column(
      String(32), primary_key=True
  )  # string because int is too large to be stored in a PSQL database.
  name = Column(UnicodeText, primary_key=True)
  value = Column(UnicodeText, nullable=False)
  backoffset = Column(Integer, nullable=False, default=0)

  def __init__(self, chat_id, name, value, backoffset):
    self.chat_id = str(chat_id)
    self.name = name
    self.value = value
    self.backoffset = backoffset

  def __repr__(self):
    return f"<Git Repo {self.name}>"


GitHub.__table__.create(bind=engine, checkfirst=True)

GIT_LOCK = threading.RLock()


def add_repo_to_db(chat_id, name, value, backoffset):
  with GIT_LOCK:
    try:
      chat_key = str(chat_id)
      if prev := SESSION.get(GitHub, (chat_key, name)):
        SESSION.delete(prev)
      repo = GitHub(chat_key, name, value, backoffset)
      SESSION.add(repo)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _get_repo_sync(chat_id, name):
  try:
    return SESSION.get(GitHub, (str(chat_id), name))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_repo(chat_id, name):
  return await asyncio.to_thread(_get_repo_sync, chat_id, name)


def _rm_repo_sync(chat_id, name):
  with GIT_LOCK:
    try:
      if repo := SESSION.get(GitHub, (str(chat_id), name)):
        SESSION.delete(repo)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def rm_repo(chat_id, name):
  return await asyncio.to_thread(_rm_repo_sync, chat_id, name)


def _get_all_repos_sync(chat_id):
  try:
    return (
        SESSION.query(GitHub)
        .filter(GitHub.chat_id == str(chat_id))
        .order_by(GitHub.name.asc())
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_all_repos(chat_id):
  return await asyncio.to_thread(_get_all_repos_sync, chat_id)