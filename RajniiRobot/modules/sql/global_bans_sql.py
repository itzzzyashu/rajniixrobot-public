import threading

from sqlalchemy import BIGINT, Boolean, Column, String, UnicodeText

from RajniiRobot.modules.sql import BASE, SESSION, engine


class GloballyBannedUsers(BASE):
    __tablename__ = "gbans"
    user_id = Column(BIGINT, primary_key=True)
    name = Column(UnicodeText, nullable=False)
    reason = Column(UnicodeText)

    def __init__(self, user_id, name, reason=None):
        self.user_id = int(user_id)
        self.name = name
        self.reason = reason

    def __repr__(self):
        return f"<GBanned User {self.name} ({self.user_id})>"

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "name": self.name,
            "reason": self.reason,
        }


class GbanSettings(BASE):
    __tablename__ = "gban_settings"
    chat_id = Column(String(14), primary_key=True)
    setting = Column(Boolean, default=True, nullable=False)

    def __init__(self, chat_id, enabled):
        self.chat_id = str(chat_id)
        self.setting = bool(enabled)

    def __repr__(self):
        return f"<Gban setting {self.chat_id} ({self.setting})>"


GloballyBannedUsers.__table__.create(bind=engine, checkfirst=True)
GbanSettings.__table__.create(bind=engine, checkfirst=True)

GBANNED_USERS_LOCK = threading.RLock()
GBAN_SETTING_LOCK = threading.RLock()
GBANNED_LIST = set()
GBANSTAT_LIST = set()


def gban_user(user_id, name, reason=None):
    with GBANNED_USERS_LOCK:
        try:
            uid = int(user_id)
            user = SESSION.query(GloballyBannedUsers).get(uid)
            if not user:
                user = GloballyBannedUsers(uid, name, reason)
            else:
                user.name = name
                user.reason = reason

            SESSION.merge(user)
            SESSION.commit()
            __load_gbanned_userid_list()
        finally:
            SESSION.close()


def update_gban_reason(user_id, name, reason=None):
    with GBANNED_USERS_LOCK:
        try:
            uid = int(user_id)
            user = SESSION.query(GloballyBannedUsers).get(uid)
            if not user:
                return None
            old_reason = user.reason
            user.name = name
            user.reason = reason

            SESSION.merge(user)
            SESSION.commit()
            return old_reason
        finally:
            SESSION.close()


def ungban_user(user_id):
    with GBANNED_USERS_LOCK:
        try:
            uid = int(user_id)
            user = SESSION.query(GloballyBannedUsers).get(uid)
            if user:
                SESSION.delete(user)

            SESSION.commit()
            __load_gbanned_userid_list()
        finally:
            SESSION.close()


def is_user_gbanned(user_id):
    return int(user_id) in GBANNED_LIST


def get_gbanned_user(user_id):
    try:
        return SESSION.query(GloballyBannedUsers).get(int(user_id))
    finally:
        SESSION.close()


def get_gban_list():
    try:
        return [x.to_dict() for x in SESSION.query(GloballyBannedUsers).all()]
    finally:
        SESSION.close()


def enable_gbans(chat_id):
    with GBAN_SETTING_LOCK:
        try:
            chat_key = str(chat_id)
            chat = SESSION.query(GbanSettings).get(chat_key)
            if not chat:
                chat = GbanSettings(chat_key, True)
            else:
                chat.setting = True

            SESSION.add(chat)
            SESSION.commit()
            GBANSTAT_LIST.discard(chat_key)
        finally:
            SESSION.close()


def disable_gbans(chat_id):
    with GBAN_SETTING_LOCK:
        try:
            chat_key = str(chat_id)
            chat = SESSION.query(GbanSettings).get(chat_key)
            if not chat:
                chat = GbanSettings(chat_key, False)
            else:
                chat.setting = False

            SESSION.add(chat)
            SESSION.commit()
            GBANSTAT_LIST.add(chat_key)
        finally:
            SESSION.close()


def does_chat_gban(chat_id):
    return str(chat_id) not in GBANSTAT_LIST


def num_gbanned_users():
    return len(GBANNED_LIST)


def __load_gbanned_userid_list():
    global GBANNED_LIST
    try:
        GBANNED_LIST = {
            int(x.user_id) for x in SESSION.query(GloballyBannedUsers).all()
        }
    finally:
        SESSION.close()


def __load_gban_stat_list():
    global GBANSTAT_LIST
    try:
        GBANSTAT_LIST = {
            str(x.chat_id)
            for x in SESSION.query(GbanSettings).all()
            if not x.setting
        }
    finally:
        SESSION.close()


def migrate_chat(old_chat_id, new_chat_id):
    with GBAN_SETTING_LOCK:
        try:
            old_key = str(old_chat_id)
            new_key = str(new_chat_id)
            chat = SESSION.query(GbanSettings).get(old_key)
            if chat:
                chat.chat_id = new_key
                SESSION.add(chat)
                SESSION.commit()

            if old_key in GBANSTAT_LIST:
                GBANSTAT_LIST.discard(old_key)
                GBANSTAT_LIST.add(new_key)
        finally:
            SESSION.close()


__load_gbanned_userid_list()
__load_gban_stat_list()