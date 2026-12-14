import threading

from sqlalchemy import Column, Integer, String, UnicodeText, distinct, func
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class StickersFilters(BASE):
  __tablename__ = "blacklist_stickers"
  chat_id = Column(String(32), primary_key=True)
  trigger = Column(UnicodeText, primary_key=True, nullable=False)

  def __init__(self, chat_id, trigger):
    self.chat_id = str(chat_id)
    self.trigger = trigger

  def __repr__(self):
    return f"<Stickers filter '{self.trigger}' for {self.chat_id}>"

  def __eq__(self, other):
    return bool(
        isinstance(other, StickersFilters)
        and self.chat_id == other.chat_id
        and self.trigger == other.trigger
    )


class StickerSettings(BASE):
  __tablename__ = "blsticker_settings"
  chat_id = Column(String(32), primary_key=True)
  blacklist_type = Column(Integer, default=1)
  value = Column(UnicodeText, default="0")

  def __init__(self, chat_id, blacklist_type=1, value="0"):
    self.chat_id = str(chat_id)
    self.blacklist_type = blacklist_type
    self.value = value

  def __repr__(self):
    return (
        f"<{self.chat_id} will executing {self.blacklist_type} for blacklist"
        " trigger.>"
    )


StickersFilters.__table__.create(bind=engine, checkfirst=True)
StickerSettings.__table__.create(bind=engine, checkfirst=True)

STICKERS_FILTER_INSERTION_LOCK = threading.RLock()
STICKSET_FILTER_INSERTION_LOCK = threading.RLock()

CHAT_STICKERS = {}
CHAT_BLSTICK_BLACKLISTS = {}


def add_to_stickers(chat_id, trigger):
  with STICKERS_FILTER_INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      stickers_filt = StickersFilters(chat_key, trigger)
      SESSION.merge(stickers_filt)
      SESSION.commit()
      CHAT_STICKERS.setdefault(chat_key, set()).add(trigger)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rm_from_stickers(chat_id, trigger):
  with STICKERS_FILTER_INSERTION_LOCK:
    chat_key = str(chat_id)
    try:
      stickers_filt = SESSION.get(StickersFilters, (chat_key, trigger))
      if stickers_filt:
        chat_set = CHAT_STICKERS.get(chat_key)
        if chat_set and trigger in chat_set:
          chat_set.remove(trigger)
        SESSION.delete(stickers_filt)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_chat_stickers(chat_id):
  return CHAT_STICKERS.get(str(chat_id), set())


def num_stickers_filters():
  try:
    return SESSION.query(StickersFilters).count()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_stickers_chat_filters(chat_id):
  try:
    return (
        SESSION.query(StickersFilters.chat_id)
        .filter(StickersFilters.chat_id == str(chat_id))
        .count()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_stickers_filter_chats():
  try:
    return SESSION.query(func.count(distinct(StickersFilters.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def set_blacklist_strength(chat_id, blacklist_type, value):
  # for blacklist_type:
  # 0 = nothing, 1 = delete, 2 = warn, 3 = mute, 4 = kick, 5 = ban, 6 = tban, 7 = tmute
  with STICKSET_FILTER_INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      curr_setting = SESSION.get(StickerSettings, chat_key)
      if not curr_setting:
        curr_setting = StickerSettings(
            chat_key, blacklist_type=int(blacklist_type), value=str(value)
        )
      else:
        curr_setting.blacklist_type = int(blacklist_type)
        curr_setting.value = str(value)

      SESSION.add(curr_setting)
      SESSION.commit()
      CHAT_BLSTICK_BLACKLISTS[chat_key] = {
          "blacklist_type": int(blacklist_type),
          "value": str(value),
      }
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_blacklist_setting(chat_id):
  setting = CHAT_BLSTICK_BLACKLISTS.get(str(chat_id))
  if setting:
    return setting["blacklist_type"], setting["value"]
  return 1, "0"


def __load_CHAT_STICKERS():
  global CHAT_STICKERS
  try:
    loaded = {}
    all_filters = SESSION.query(StickersFilters).all()
    for filt in all_filters:
      loaded.setdefault(filt.chat_id, set()).add(filt.trigger)
    CHAT_STICKERS = loaded
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def __load_chat_stickerset_blacklists():
  global CHAT_BLSTICK_BLACKLISTS
  try:
    loaded_settings = {}
    chats_settings = SESSION.query(StickerSettings).all()
    for setting in chats_settings:
      loaded_settings[setting.chat_id] = {
          "blacklist_type": setting.blacklist_type,
          "value": setting.value,
      }
    CHAT_BLSTICK_BLACKLISTS = loaded_settings
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with STICKERS_FILTER_INSERTION_LOCK:
    old_key = str(old_chat_id)
    new_key = str(new_chat_id)
    try:
      chat_filters = (
          SESSION.query(StickersFilters)
          .filter(StickersFilters.chat_id == old_key)
          .all()
      )
      for filt in chat_filters:
        filt.chat_id = new_key
      SESSION.commit()

      if old_key in CHAT_STICKERS:
        CHAT_STICKERS[new_key] = CHAT_STICKERS.pop(old_key)
      if old_key in CHAT_BLSTICK_BLACKLISTS:
        CHAT_BLSTICK_BLACKLISTS[new_key] = CHAT_BLSTICK_BLACKLISTS.pop(old_key)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


__load_CHAT_STICKERS()
__load_chat_stickerset_blacklists()