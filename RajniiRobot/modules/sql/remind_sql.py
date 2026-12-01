import threading
import time

from sqlalchemy import Column, Integer, String, UnicodeText
from sqlalchemy.sql.sqltypes import BigInteger

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Reminds(BASE):
    __tablename__ = "reminds"
    chat_id = Column(String(14), primary_key=True)
    time_seconds = Column(Integer, primary_key=True)
    remind_message = Column(UnicodeText, default="")
    user_id = Column(BigInteger, default=0)

    def __init__(self, chat_id, time_seconds):
        self.chat_id = str(chat_id)
        self.time_seconds = int(time_seconds)

    def __repr__(self):
        return f"<remind in {self.chat_id} for time {self.time_seconds}>"


Reminds.__table__.create(bind=engine, checkfirst=True)

INSERTION_LOCK = threading.RLock()

REMINDERS = {}


def set_remind(chat_id, time_sec, remind_message, user_id):
    with INSERTION_LOCK:
        cid = str(chat_id)
        ts = int(time_sec)
        try:
            reminds = SESSION.query(Reminds).get((cid, ts))
            if not reminds:
                reminds = Reminds(cid, ts)
            reminds.remind_message = remind_message
            reminds.user_id = user_id
            SESSION.add(reminds)
            SESSION.commit()
            REMINDERS.setdefault(ts, []).append(
                {
                    "chat_id": cid,
                    "message": remind_message,
                    "user_id": user_id,
                }
            )
        finally:
            SESSION.close()


def rem_remind(chat_id, time_sec, remind_message, user_id):
    with INSERTION_LOCK:
        cid = str(chat_id)
        ts = int(time_sec)
        try:
            reminds = SESSION.query(Reminds).get((cid, ts))
            if reminds:
                SESSION.delete(reminds)
                SESSION.commit()
                entry = {
                    "chat_id": cid,
                    "message": remind_message,
                    "user_id": user_id,
                }
                if entry in REMINDERS.get(ts, []):
                    REMINDERS[ts].remove(entry)
                if not REMINDERS.get(ts):
                    REMINDERS.pop(ts, None)
                return True
            return False
        finally:
            SESSION.close()


def get_remind_in_chat(chat_id, timestamp):
    try:
        return (
            SESSION.query(Reminds)
            .filter(
                Reminds.chat_id == str(chat_id),
                Reminds.time_seconds == int(timestamp),
            )
            .first()
        )
    finally:
        SESSION.close()


def num_reminds_in_chat(chat_id):
    try:
        return (
            SESSION.query(Reminds)
            .filter(Reminds.chat_id == str(chat_id))
            .count()
        )
    finally:
        SESSION.close()


def get_reminds_in_chat(chat_id):
    try:
        return (
            SESSION.query(Reminds)
            .filter(Reminds.chat_id == str(chat_id))
            .order_by(Reminds.time_seconds.asc())
            .all()
        )
    finally:
        SESSION.close()


def __get_all_reminds():
    now_ts = round(time.time())
    try:
        chats = SESSION.query(Reminds).all()
        for chat in chats:
            if (chat.time_seconds <= now_ts) or chat.user_id == 0:
                try:
                    rem_remind(
                        chat.chat_id,
                        chat.time_seconds,
                        chat.remind_message,
                        chat.user_id,
                    )
                except Exception:
                    pass
                continue
            REMINDERS.setdefault(chat.time_seconds, []).append(
                {
                    "chat_id": chat.chat_id,
                    "message": chat.remind_message,
                    "user_id": chat.user_id,
                }
            )
    finally:
        SESSION.close()


__get_all_reminds()