import threading

from sqlalchemy import (
    BIGINT,
    Boolean,
    Column,
    Integer,
    String,
    UnicodeText,
    distinct,
    func,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Warns(BASE):
  __tablename__ = "warns"
  user_id = Column(BIGINT, primary_key=True)
  chat_id = Column(String(32), primary_key=True)
  num_warns = Column(Integer, default=0)
  reasons = Column(postgresql.ARRAY(UnicodeText))

  def __init__(self, user_id, chat_id):
    self.user_id = int(user_id)
    self.chat_id = str(chat_id)
    self.num_warns = 0
    self.reasons = []

  def __repr__(self):
    return (
        f"<{self.num_warns} warns for {self.user_id} "
        f"in {self.chat_id} for reasons {self.reasons}>"
    )


class WarnFilters(BASE):
  __tablename__ = "warn_filters"
  chat_id = Column(String(32), primary_key=True)
  keyword = Column(UnicodeText, primary_key=True, nullable=False)
  reply = Column(UnicodeText, nullable=False)

  def __init__(self, chat_id, keyword, reply):
    self.chat_id = str(chat_id)
    self.keyword = keyword
    self.reply = reply

  def __repr__(self):
    return f"<Permissions for {self.chat_id}>"

  def __eq__(self, other):
    return bool(
        isinstance(other, WarnFilters)
        and self.chat_id == other.chat_id
        and self.keyword == other.keyword
    )


class WarnSettings(BASE):
  __tablename__ = "warn_settings"
  chat_id = Column(String(32), primary_key=True)
  warn_limit = Column(Integer, default=3)
  soft_warn = Column(Boolean, default=False)

  def __init__(self, chat_id, warn_limit=3, soft_warn=False):
    self.chat_id = str(chat_id)
    self.warn_limit = int(warn_limit)
    self.soft_warn = bool(soft_warn)

  def __repr__(self):
    return f"<{self.chat_id} has {self.warn_limit} possible warns.>"


Warns.__table__.create(bind=engine, checkfirst=True)
WarnFilters.__table__.create(bind=engine, checkfirst=True)
WarnSettings.__table__.create(bind=engine, checkfirst=True)

WARN_INSERTION_LOCK = threading.RLock()
WARN_FILTER_INSERTION_LOCK = threading.RLock()
WARN_SETTINGS_LOCK = threading.RLock()

WARN_FILTERS = {}


def warn_user(user_id, chat_id, reason=None):
  with WARN_INSERTION_LOCK:
    try:
      uid = int(user_id)
      cid = str(chat_id)
      warned_user = SESSION.get(Warns, (uid, cid))
      if not warned_user:
        warned_user = Warns(uid, cid)

      warned_user.num_warns = (warned_user.num_warns or 0) + 1
      current_reasons = list(warned_user.reasons or [])
      if reason:
        current_reasons.append(reason)
      warned_user.reasons = current_reasons

      SESSION.add(warned_user)
      SESSION.commit()
      return warned_user.num_warns, list(warned_user.reasons)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def remove_warn(user_id, chat_id):
  with WARN_INSERTION_LOCK:
    try:
      uid = int(user_id)
      cid = str(chat_id)
      removed = False
      warned_user = SESSION.get(Warns, (uid, cid))

      if warned_user and (warned_user.num_warns or 0) > 0:
        warned_user.num_warns -= 1
        reasons_list = list(warned_user.reasons or [])
        if reasons_list:
          reasons_list.pop()
        warned_user.reasons = reasons_list
        SESSION.add(warned_user)
        SESSION.commit()
        removed = True

      return removed
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def reset_warns(user_id, chat_id):
  with WARN_INSERTION_LOCK:
    try:
      uid = int(user_id)
      cid = str(chat_id)
      warned_user = SESSION.get(Warns, (uid, cid))
      if warned_user:
        warned_user.num_warns = 0
        warned_user.reasons = []
        SESSION.add(warned_user)
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_warns(user_id, chat_id):
  try:
    user = SESSION.get(Warns, (int(user_id), str(chat_id)))
    if not user:
      return None
    return user.num_warns, list(user.reasons or [])
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def add_warn_filter(chat_id, keyword, reply):
  with WARN_FILTER_INSERTION_LOCK:
    try:
      cid = str(chat_id)
      warn_filt = WarnFilters(cid, keyword, reply)

      SESSION.merge(warn_filt)
      SESSION.commit()

      existing = WARN_FILTERS.get(cid, [])
      if keyword not in existing:
        WARN_FILTERS[cid] = sorted(
            existing + [keyword],
            key=lambda x: (-len(x), x),
        )
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def remove_warn_filter(chat_id, keyword):
  with WARN_FILTER_INSERTION_LOCK:
    try:
      cid = str(chat_id)
      warn_filt = SESSION.get(WarnFilters, (cid, keyword))
      if warn_filt:
        SESSION.delete(warn_filt)
        SESSION.commit()
        if keyword in WARN_FILTERS.get(cid, []):
          WARN_FILTERS[cid].remove(keyword)
        return True
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_chat_warn_triggers(chat_id):
  return WARN_FILTERS.get(str(chat_id), [])


def get_chat_warn_filters(chat_id):
  try:
    return (
        SESSION.query(WarnFilters)
        .filter(WarnFilters.chat_id == str(chat_id))
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def get_warn_filter(chat_id, keyword):
  try:
    return SESSION.get(WarnFilters, (str(chat_id), keyword))
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def set_warn_limit(chat_id, warn_limit):
  with WARN_SETTINGS_LOCK:
    try:
      cid = str(chat_id)
      curr_setting = SESSION.get(WarnSettings, cid)
      if not curr_setting:
        curr_setting = WarnSettings(cid, warn_limit=int(warn_limit))
      else:
        curr_setting.warn_limit = int(warn_limit)

      SESSION.add(curr_setting)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def set_warn_strength(chat_id, soft_warn):
  with WARN_SETTINGS_LOCK:
    try:
      cid = str(chat_id)
      curr_setting = SESSION.get(WarnSettings, cid)
      if not curr_setting:
        curr_setting = WarnSettings(cid, soft_warn=bool(soft_warn))
      else:
        curr_setting.soft_warn = bool(soft_warn)

      SESSION.add(curr_setting)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_warn_setting(chat_id):
  try:
    setting = SESSION.get(WarnSettings, str(chat_id))
    if setting:
      return setting.warn_limit, bool(setting.soft_warn)
    return 3, False
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_warns():
  try:
    return SESSION.query(func.sum(Warns.num_warns)).scalar() or 0
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_warn_chats():
  try:
    return SESSION.query(func.count(distinct(Warns.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_warn_filters():
  try:
    return SESSION.query(WarnFilters).count()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_warn_chat_filters(chat_id):
  try:
    return (
        SESSION.query(WarnFilters.chat_id)
        .filter(WarnFilters.chat_id == str(chat_id))
        .count()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def num_warn_filter_chats():
  try:
    return SESSION.query(func.count(distinct(WarnFilters.chat_id))).scalar()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def __load_chat_warn_filters():
  global WARN_FILTERS
  try:
    loaded = {}
    all_filters = SESSION.query(WarnFilters).all()
    for filt in all_filters:
      loaded.setdefault(filt.chat_id, []).append(filt.keyword)

    WARN_FILTERS = {
        chat_key: sorted(set(keywords), key=lambda i: (-len(i), i))
        for chat_key, keywords in loaded.items()
    }
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def migrate_chat(old_chat_id, new_chat_id):
  old_key = str(old_chat_id)
  new_key = str(new_chat_id)

  with WARN_INSERTION_LOCK:
    try:
      chat_notes = SESSION.query(Warns).filter(Warns.chat_id == old_key).all()
      for note in chat_notes:
        note.chat_id = new_key
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()

  with WARN_FILTER_INSERTION_LOCK:
    try:
      chat_filters = (
          SESSION.query(WarnFilters)
          .filter(WarnFilters.chat_id == old_key)
          .all()
      )
      for filt in chat_filters:
        filt.chat_id = new_key
      SESSION.commit()

      if old_key in WARN_FILTERS:
        WARN_FILTERS[new_key] = WARN_FILTERS.pop(old_key)
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()

  with WARN_SETTINGS_LOCK:
    try:
      chat_settings = (
          SESSION.query(WarnSettings)
          .filter(WarnSettings.chat_id == old_key)
          .all()
      )
      for setting in chat_settings:
        setting.chat_id = new_key
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


__load_chat_warn_filters()