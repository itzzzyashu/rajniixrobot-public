import asyncio
import threading

from sqlalchemy import Column, Integer, String, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class ClearCmd(BASE):
  __tablename__ = "clear_cmd"
  chat_id = Column(String(32), primary_key=True)
  cmd = Column(UnicodeText, primary_key=True, nullable=False)
  time = Column(Integer)

  def __init__(self, chat_id, cmd, time):
    self.chat_id = str(chat_id)
    self.cmd = cmd
    self.time = time


ClearCmd.__table__.create(bind=engine, checkfirst=True)

CLEAR_CMD_LOCK = threading.RLock()


def _get_allclearcmd_sync(chat_id):
  try:
    return (
        SESSION.query(ClearCmd).filter(ClearCmd.chat_id == str(chat_id)).all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_allclearcmd(chat_id):
  return await asyncio.to_thread(_get_allclearcmd_sync, chat_id)


def _get_clearcmd_sync(chat_id, cmd):
  try:
    clear_cmd = SESSION.get(ClearCmd, (str(chat_id), cmd))
    return clear_cmd if clear_cmd else False
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def get_clearcmd(chat_id, cmd):
  return await asyncio.to_thread(_get_clearcmd_sync, chat_id, cmd)


def set_clearcmd(chat_id, cmd, time):
  with CLEAR_CMD_LOCK:
    try:
      chat_key = str(chat_id)
      clear_cmd = SESSION.get(ClearCmd, (chat_key, cmd))
      if not clear_cmd:
        clear_cmd = ClearCmd(chat_key, cmd, time)
      else:
        clear_cmd.time = time

      SESSION.add(clear_cmd)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _del_clearcmd_sync(chat_id, cmd):
  with CLEAR_CMD_LOCK:
    try:
      del_cmd = SESSION.get(ClearCmd, (str(chat_id), cmd))
      if del_cmd:
        SESSION.delete(del_cmd)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def del_clearcmd(chat_id, cmd):
  return await asyncio.to_thread(_del_clearcmd_sync, chat_id, cmd)


def _del_allclearcmd_sync(chat_id):
  with CLEAR_CMD_LOCK:
    try:
      del_cmd = (
          SESSION.query(ClearCmd).filter(ClearCmd.chat_id == str(chat_id)).all()
      )
      if del_cmd:
        for cmd in del_cmd:
          SESSION.delete(cmd)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def del_allclearcmd(chat_id):
  return await asyncio.to_thread(_del_allclearcmd_sync, chat_id)


def migrate_chat(old_chat_id, new_chat_id):
  with CLEAR_CMD_LOCK:
    try:
      chat_filters = (
          SESSION.query(ClearCmd)
          .filter(ClearCmd.chat_id == str(old_chat_id))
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