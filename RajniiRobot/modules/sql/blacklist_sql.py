import threading

from sqlalchemy import Column, Integer, String, UnicodeText, distinct, func
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class BlackListFilters(BASE):
  __tablename__ = "blacklist"
  chat_id = Column(String(32), primary_key=True)
  trigger = Column(UnicodeText, primary_key=True, nullable=False)

  def __init__(self, chat_id, trigger):
    self.chat_id = str(chat_id)
    self.trigger = trigger

  def __repr__(self):
    return f"<Blacklist filter '{self.trigger}' for {self.chat_id}>"

  def __eq__(self, other):
    return bool(
        isinstance(other, BlackListFilters)
        and self.chat_id == other.chat_id
        and self.trigger == other.trigger
    )


class BlacklistSettings(BASE):
  __tablename__ = "blacklist_settings"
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


BlackListFilters.__table__.create(bind=engine, checkfirst=True)
BlacklistSettings.__table__.create(bind=engine, checkfirst=True)

BLACKLIST_FILTER_INSERTION_LOCK = threading.RLock()
BLACKLIST_SETTINGS_INSERTION_LOCK = threading.RLock()

CHAT_BLACKLISTS = {}
CHAT_SETTINGS_BLACKLISTS = {}


def add_to_blacklist(chat_id, trigger):
  with BLACKLIST_FILTER_INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      blacklist_filt = BlackListFilters(chat_key, trigger)
      SESSION.merge(blacklist_filt)
      SESSION.commit()
      CHAT_BLACKLISTS.setdefault(chat_key, set()).add(trigger)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def rm_from_blacklist(chat_id, trigger):
  with BLACKLIST_FILTER_INSERTION_LOCK:
    chat_key = str(chat_id)
    try:
      blacklist_filt = SESSION.get(BlackListFilters, (chat_key, trigger))
      if blacklist_filt:
        chat_set = CHAT_BLACKLISTS.get(chat_key)
        if chat_set and trigger in chat_set:
          chat_set.remove(trigger)
        SESSION.delete(blacklist_filt)
        SESSION.commit()
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_chat_blacklist(chat_id):
  return CHAT_BLACKLISTS.get(str(chat_id), set())


def num_blacklist_filters():
  try:
    return SESSION.query(BlackListFilters).count()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_blacklist_chat_filters(chat_id):
  try:
    return (
        SESSION.query(BlackListFilters.chat_id)
        .filter(BlackListFilters.chat_id == str(chat_id))
        .count()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_blacklist_filter_chats():
  try:
    return SESSION.query(func.count(distinct(BlackListFilters.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def set_blacklist_strength(chat_id, blacklist_type, value):
  # for blacklist_type:
  # 0 = nothing, 1 = delete, 2 = warn, 3 = mute, 4 = kick, 5 = ban, 6 = tban, 7 = tmute
  with BLACKLIST_SETTINGS_INSERTION_LOCK:
    try:
      chat_key = str(chat_id)
      curr_setting = SESSION.get(BlacklistSettings, chat_key)
      if not curr_setting:
        curr_setting = BlacklistSettings(
            chat_key, blacklist_type=int(blacklist_type), value=str(value)
        )
      else:
        curr_setting.blacklist_type = int(blacklist_type)
        curr_setting.value = str(value)

      SESSION.add(curr_setting)
      SESSION.commit()
      CHAT_SETTINGS_BLACKLISTS[chat_key] = {
          "blacklist_type": int(blacklist_type),
          "value": str(value),
      }
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_blacklist_setting(chat_id):
  setting = CHAT_SETTINGS_BLACKLISTS.get(str(chat_id))
  if setting:
    return setting["blacklist_type"], setting["value"]
  return 1, "0"


def __load_chat_blacklists():
  global CHAT_BLACKLISTS
  try:
    loaded = {}
    all_filters = SESSION.query(BlackListFilters).all()
    for filt in all_filters:
      loaded.setdefault(filt.chat_id, set()).add(filt.trigger)
    CHAT_BLACKLISTS = loaded
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def __load_chat_settings_blacklists():
  global CHAT_SETTINGS_BLACKLISTS
  try:
    loaded_settings = {}
    chats_settings = SESSION.query(BlacklistSettings).all()
    for setting in chats_settings:
      loaded_settings[setting.chat_id] = {
          "blacklist_type": setting.blacklist_type,
          "value": setting.value,
      }
    CHAT_SETTINGS_BLACKLISTS = loaded_settings
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  with BLACKLIST_FILTER_INSERTION_LOCK:
    old_key = str(old_chat_id)
    new_key = str(new_chat_id)
    try:
      chat_filters = (
          SESSION.query(BlackListFilters)
          .filter(BlackListFilters.chat_id == old_key)
          .all()
      )
      for filt in chat_filters:
        filt.chat_id = new_key
      SESSION.commit()

      if old_key in CHAT_BLACKLISTS:
        CHAT_BLACKLISTS[new_key] = CHAT_BLACKLISTS.pop(old_key)
      if old_key in CHAT_SETTINGS_BLACKLISTS:
        CHAT_SETTINGS_BLACKLISTS[new_key] = CHAT_SETTINGS_BLACKLISTS.pop(
            old_key
        )
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


__load_chat_blacklists()
__load_chat_settings_blacklists()