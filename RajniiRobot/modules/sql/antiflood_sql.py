import threading

from sqlalchemy import BIGINT, Column, Integer, String, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine

DEF_COUNT = 1
DEF_LIMIT = 0
DEF_OBJ = (None, DEF_COUNT, DEF_LIMIT)


class FloodControl(BASE):
  __tablename__ = "antiflood"
  chat_id = Column(String(32), primary_key=True)
  user_id = Column(BIGINT)
  count = Column(Integer, default=DEF_COUNT)
  limit = Column(Integer, default=DEF_LIMIT)

  def __init__(self, chat_id):
    self.chat_id = str(chat_id)

  def __repr__(self):
    return f"<flood control for {self.chat_id}>"


class FloodSettings(BASE):
  __tablename__ = "antiflood_settings"
  chat_id = Column(String(32), primary_key=True)
  flood_type = Column(Integer, default=1)
  value = Column(UnicodeText, default="0")

  def __init__(self, chat_id, flood_type=1, value="0"):
    self.chat_id = str(chat_id)
    self.flood_type = flood_type
    self.value = value

  def __repr__(self):
    return f"<{self.chat_id} will executing {self.flood_type} for flood.>"


FloodControl.__table__.create(bind=engine, checkfirst=True)
FloodSettings.__table__.create(bind=engine, checkfirst=True)

INSERTION_FLOOD_LOCK = threading.RLock()
INSERTION_FLOOD_SETTINGS_LOCK = threading.RLock()

CHAT_FLOOD = {}


def set_flood(chat_id, amount):
  with INSERTION_FLOOD_LOCK:
    try:
      chat_key = str(chat_id)
      flood = SESSION.get(FloodControl, chat_key)
      if not flood:
        flood = FloodControl(chat_key)

      flood.user_id = None
      flood.limit = amount

      SESSION.add(flood)
      SESSION.commit()
      CHAT_FLOOD[chat_key] = (None, DEF_COUNT, amount)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def update_flood(chat_id: str, user_id) -> bool:
  chat_key = str(chat_id)
  if chat_key in CHAT_FLOOD:
    curr_user_id, count, limit = CHAT_FLOOD.get(chat_key, DEF_OBJ)

    if limit == 0:
      return False

    if user_id != curr_user_id or user_id is None:
      CHAT_FLOOD[chat_key] = (user_id, DEF_COUNT, limit)
      return False

    count += 1
    if count > limit:
      CHAT_FLOOD[chat_key] = (None, DEF_COUNT, limit)
      return True

    CHAT_FLOOD[chat_key] = (user_id, count, limit)
    return False

  return False


def get_flood_limit(chat_id):
  return CHAT_FLOOD.get(str(chat_id), DEF_OBJ)[2]


def set_flood_strength(chat_id, flood_type, value):
  # for flood_type:
  # 1 = ban, 2 = kick, 3 = mute, 4 = tban, 5 = tmute
  with INSERTION_FLOOD_SETTINGS_LOCK:
    try:
      chat_key = str(chat_id)
      curr_setting = SESSION.get(FloodSettings, chat_key)
      if not curr_setting:
        curr_setting = FloodSettings(
            chat_key,
            flood_type=int(flood_type),
            value=str(value),
        )
      else:
        curr_setting.flood_type = int(flood_type)
        curr_setting.value = str(value)

      SESSION.add(curr_setting)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_flood_setting(chat_id):
  try:
    setting = SESSION.get(FloodSettings, str(chat_id))
    if setting:
      return setting.flood_type, setting.value
    return 1, "0"
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with INSERTION_FLOOD_LOCK:
    try:
      old_key = str(old_chat_id)
      new_key = str(new_chat_id)
      flood = SESSION.get(FloodControl, old_key)
      if flood:
        CHAT_FLOOD[new_key] = CHAT_FLOOD.get(old_key, DEF_OBJ)
        flood.chat_id = new_key
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def __load_flood_settings():
  global CHAT_FLOOD
  try:
    all_chats = SESSION.query(FloodControl).all()
    CHAT_FLOOD = {
        chat.chat_id: (None, DEF_COUNT, chat.limit) for chat in all_chats
    }
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


__load_flood_settings()