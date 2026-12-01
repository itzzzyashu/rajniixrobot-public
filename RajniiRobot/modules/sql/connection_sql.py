import threading
import time
from typing import Union

from sqlalchemy import BIGINT, Boolean, Column, Integer, String, UnicodeText

from RajniiRobot.modules.sql import BASE, SESSION, engine


class ChatAccessConnectionSettings(BASE):
    __tablename__ = "access_connection"
    chat_id = Column(String(14), primary_key=True)
    allow_connect_to_chat = Column(Boolean, default=True)

    def __init__(self, chat_id, allow_connect_to_chat):
        self.chat_id = str(chat_id)
        self.allow_connect_to_chat = bool(allow_connect_to_chat)

    def __repr__(self):
        return f"<Chat access settings ({self.chat_id}) is {self.allow_connect_to_chat}>"


class Connection(BASE):
    __tablename__ = "connection"
    user_id = Column(BIGINT, primary_key=True)
    chat_id = Column(String(14))

    def __init__(self, user_id, chat_id):
        self.user_id = int(user_id)
        self.chat_id = str(chat_id)


class ConnectionHistory(BASE):
    __tablename__ = "connection_history"
    user_id = Column(BIGINT, primary_key=True)
    chat_id = Column(String(14), primary_key=True)
    chat_name = Column(UnicodeText)
    conn_time = Column(Integer)

    def __init__(self, user_id, chat_id, chat_name, conn_time):
        self.user_id = int(user_id)
        self.chat_id = str(chat_id)
        self.chat_name = str(chat_name)
        self.conn_time = int(conn_time)

    def __repr__(self):
        return f"<connection user {self.user_id} history {self.chat_id}>"


ChatAccessConnectionSettings.__table__.create(bind=engine, checkfirst=True)
Connection.__table__.create(bind=engine, checkfirst=True)
ConnectionHistory.__table__.create(bind=engine, checkfirst=True)

CHAT_ACCESS_LOCK = threading.RLock()
CONNECTION_INSERTION_LOCK = threading.RLock()
CONNECTION_HISTORY_LOCK = threading.RLock()

HISTORY_CONNECT = {}


def allow_connect_to_chat(chat_id: Union[str, int]) -> bool:
    try:
        chat_setting = SESSION.query(ChatAccessConnectionSettings).get(str(chat_id))
        if chat_setting:
            return bool(chat_setting.allow_connect_to_chat)
        return False
    finally:
        SESSION.close()


def set_allow_connect_to_chat(chat_id: Union[int, str], setting: bool):
    with CHAT_ACCESS_LOCK:
        try:
            chat_key = str(chat_id)
            chat_setting = SESSION.query(ChatAccessConnectionSettings).get(chat_key)
            if not chat_setting:
                chat_setting = ChatAccessConnectionSettings(chat_key, bool(setting))
            else:
                chat_setting.allow_connect_to_chat = bool(setting)

            SESSION.add(chat_setting)
            SESSION.commit()
        finally:
            SESSION.close()


def connect(user_id, chat_id):
    with CONNECTION_INSERTION_LOCK:
        try:
            uid = int(user_id)
            prev = SESSION.query(Connection).get(uid)
            if prev:
                SESSION.delete(prev)
            connect_to_chat = Connection(uid, str(chat_id))
            SESSION.add(connect_to_chat)
            SESSION.commit()
            return True
        finally:
            SESSION.close()


def get_connected_chat(user_id):
    try:
        return SESSION.query(Connection).get(int(user_id))
    finally:
        SESSION.close()


def curr_connection(chat_id):
    try:
        return SESSION.query(Connection).filter(Connection.chat_id == str(chat_id)).first()
    finally:
        SESSION.close()


def disconnect(user_id):
    with CONNECTION_INSERTION_LOCK:
        try:
            conn = SESSION.query(Connection).get(int(user_id))
            if conn:
                SESSION.delete(conn)
                SESSION.commit()
                return True
            return False
        finally:
            SESSION.close()


def add_history_conn(user_id, chat_id, chat_name):
    with CONNECTION_HISTORY_LOCK:
        try:
            uid = int(user_id)
            cid = str(chat_id)
            conn_time = int(time.time())

            user_hist = HISTORY_CONNECT.setdefault(uid, {})
            counting = (
                SESSION.query(ConnectionHistory.user_id)
                .filter(ConnectionHistory.user_id == uid)
                .count()
            )

            existing_times = {
                entry["chat_id"]: conn_key for conn_key, entry in user_hist.items()
            }
            if cid in existing_times:
                old_time = existing_times[cid]
                delold = SESSION.query(ConnectionHistory).get((uid, cid))
                if delold:
                    SESSION.delete(delold)
                user_hist.pop(old_time, None)
            elif counting >= 5:
                todel = list(user_hist.keys())
                todel.reverse()
                for old_key in todel[4:]:
                    old_cid = user_hist[old_key]["chat_id"]
                    delold = SESSION.query(ConnectionHistory).get((uid, old_cid))
                    if delold:
                        SESSION.delete(delold)
                    user_hist.pop(old_key, None)

            delold = SESSION.query(ConnectionHistory).get((uid, cid))
            if delold:
                SESSION.delete(delold)

            history = ConnectionHistory(uid, cid, chat_name, conn_time)
            SESSION.add(history)
            SESSION.commit()

            user_hist[conn_time] = {
                "chat_name": chat_name,
                "chat_id": cid,
            }
        finally:
            SESSION.close()


def get_history_conn(user_id):
    return HISTORY_CONNECT.setdefault(int(user_id), {})


def clear_history_conn(user_id):
    with CONNECTION_HISTORY_LOCK:
        try:
            uid = int(user_id)
            user_hist = HISTORY_CONNECT.get(uid, {})
            for conn_key, entry in list(user_hist.items()):
                old_cid = entry["chat_id"]
                delold = SESSION.query(ConnectionHistory).get((uid, old_cid))
                if delold:
                    SESSION.delete(delold)
                user_hist.pop(conn_key, None)
            SESSION.commit()
            return True
        finally:
            SESSION.close()


def __load_user_history():
    global HISTORY_CONNECT
    try:
        qall = SESSION.query(ConnectionHistory).all()
        loaded = {}
        for row in qall:
            loaded.setdefault(row.user_id, {})[row.conn_time] = {
                "chat_name": row.chat_name,
                "chat_id": row.chat_id,
            }
        HISTORY_CONNECT = loaded
    finally:
        SESSION.close()


__load_user_history()