import threading

from sqlalchemy import Column, Integer, UnicodeText
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class RSS(BASE):
  __tablename__ = "rss_feed"
  id = Column(Integer, primary_key=True)
  chat_id = Column(UnicodeText, nullable=False)
  feed_link = Column(UnicodeText)
  old_entry_link = Column(UnicodeText)

  def __init__(self, chat_id, feed_link, old_entry_link):
    self.chat_id = str(chat_id)
    self.feed_link = feed_link
    self.old_entry_link = old_entry_link

  def __repr__(self):
    return (
        f"<RSS for chatID {self.chat_id} at feed_link {self.feed_link} "
        f"with old_entry_link {self.old_entry_link}>"
    )


RSS.__table__.create(bind=engine, checkfirst=True)
INSERTION_LOCK = threading.RLock()


def check_url_availability(tg_chat_id, tg_feed_link):
  try:
    return (
        SESSION.query(RSS)
        .filter(
            RSS.feed_link == tg_feed_link, RSS.chat_id == str(tg_chat_id)
        )
        .all()
    )
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def add_url(tg_chat_id, tg_feed_link, tg_old_entry_link):
  with INSERTION_LOCK:
    try:
      action = RSS(str(tg_chat_id), tg_feed_link, tg_old_entry_link)
      SESSION.add(action)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def remove_url(tg_chat_id, tg_feed_link):
  with INSERTION_LOCK:
    try:
      matches = (
          SESSION.query(RSS)
          .filter(
              RSS.feed_link == tg_feed_link, RSS.chat_id == str(tg_chat_id)
          )
          .all()
      )
      for row in matches:
        SESSION.delete(row)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def get_urls(tg_chat_id):
  try:
    return SESSION.query(RSS).filter(RSS.chat_id == str(tg_chat_id)).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def get_all():
  try:
    return SESSION.query(RSS).all()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def update_url(row_id, new_entry_links):
  if not new_entry_links:
    return
  with INSERTION_LOCK:
    try:
      row = SESSION.get(RSS, row_id)
      if row:
        row.old_entry_link = new_entry_links[0]
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()