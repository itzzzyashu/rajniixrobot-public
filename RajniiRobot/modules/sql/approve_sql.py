import asyncio
import threading

from sqlalchemy import BIGINT, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Approvals(BASE):
  __tablename__ = "approval"
  chat_id = Column(String(32), primary_key=True)
  user_id = Column(BIGINT, primary_key=True)

  def __init__(self, chat_id, user_id):
    self.chat_id = str(chat_id)
    self.user_id = user_id

  def __repr__(self):
    return f"<Approve {self.user_id}>"


Approvals.__table__.create(bind=engine, checkfirst=True)

APPROVE_INSERTION_LOCK = threading.RLock()


def approve(chat_id, user_id):
  with APPROVE_INSERTION_LOCK:
    try:
      approve_user = Approvals(str(chat_id), user_id)
      SESSION.merge(approve_user)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _is_approved_sync(chat_id, user_id):
  try:
    return SESSION.get(Approvals, (str(chat_id), user_id))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def is_approved(chat_id, user_id):
  return await asyncio.to_thread(_is_approved_sync, chat_id, user_id)


def _disapprove_sync(chat_id, user_id):
  with APPROVE_INSERTION_LOCK:
    try:
      disapprove_user = SESSION.get(Approvals, (str(chat_id), user_id))
      if disapprove_user:
        SESSION.delete(disapprove_user)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def disapprove(chat_id, user_id):
  return await asyncio.to_thread(_disapprove_sync, chat_id, user_id)


def _list_approved_sync(chat_id):
  try:
    return (
        SESSION.query(Approvals)
        .filter(Approvals.chat_id == str(chat_id))
        .order_by(Approvals.user_id.asc())
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


async def list_approved(chat_id):
  return await asyncio.to_thread(_list_approved_sync, chat_id)