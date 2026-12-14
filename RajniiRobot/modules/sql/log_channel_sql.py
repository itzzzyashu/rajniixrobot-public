import threading

from sqlalchemy import Column, String, distinct, func
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class GroupLogs(BASE):
  __tablename__ = "log_channels"
  chat_id = Column(String(32), primary_key=True)
  log_channel = Column(String(32), nullable=False)

  def __init__(self, chat_id, log_channel):
    self.chat_id = str(chat_id)
    self.log_channel = str(log_channel)


GroupLogs.__table__.create(bind=engine, checkfirst=True)

LOGS_INSERTION_LOCK = threading.RLock()

CHANNELS = {}


def set_chat_log_channel(chat_id, log_channel):
  with LOGS_INSERTION_LOCK:
    chat_key = str(chat_id)
    log_key = str(log_channel)
    try:
      res = SESSION.get(GroupLogs, chat_key)
      if res:
        res.log_channel = log_key
      else:
        res = GroupLogs(chat_key, log_key)
        SESSION.add(res)

      SESSION.commit()
      CHANNELS[chat_key] = log_key
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_chat_log_channel(chat_id):
  return CHANNELS.get(str(chat_id))


def stop_chat_logging(chat_id):
  with LOGS_INSERTION_LOCK:
    chat_key = str(chat_id)
    try:
      res = SESSION.get(GroupLogs, chat_key)
      if res:
        log_channel = res.log_channel
        SESSION.delete(res)
        SESSION.commit()
        CHANNELS.pop(chat_key, None)
        return log_channel
      return None
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def num_logchannels():
  try:
    return SESSION.query(func.count(distinct(GroupLogs.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with LOGS_INSERTION_LOCK:
    old_key = str(old_chat_id)
    new_key = str(new_chat_id)
    try:
      chat = SESSION.get(GroupLogs, old_key)
      if chat:
        chat.chat_id = new_key
        SESSION.add(chat)
        SESSION.commit()
        if old_key in CHANNELS:
          CHANNELS[new_key] = CHANNELS.pop(old_key)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def __load_log_channels():
  global CHANNELS
  try:
    all_chats = SESSION.query(GroupLogs).all()
    CHANNELS = {
        str(chat.chat_id): str(chat.log_channel) for chat in all_chats
    }
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


__load_log_channels()