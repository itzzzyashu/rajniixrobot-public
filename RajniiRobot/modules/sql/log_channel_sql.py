import threading

from sqlalchemy import Column, String, distinct, func

from RajniiRobot.modules.sql import BASE, SESSION, engine


class GroupLogs(BASE):
    __tablename__ = "log_channels"
    chat_id = Column(String(14), primary_key=True)
    log_channel = Column(String(14), nullable=False)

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
            res = SESSION.query(GroupLogs).get(chat_key)
            if res:
                res.log_channel = log_key
            else:
                res = GroupLogs(chat_key, log_key)
                SESSION.add(res)

            CHANNELS[chat_key] = log_key
            SESSION.commit()
        finally:
            SESSION.close()


def get_chat_log_channel(chat_id):
    return CHANNELS.get(str(chat_id))


def stop_chat_logging(chat_id):
    with LOGS_INSERTION_LOCK:
        chat_key = str(chat_id)
        try:
            res = SESSION.query(GroupLogs).get(chat_key)
            if res:
                CHANNELS.pop(chat_key, None)
                log_channel = res.log_channel
                SESSION.delete(res)
                SESSION.commit()
                return log_channel
            return None
        finally:
            SESSION.close()


def num_logchannels():
    try:
        return SESSION.query(func.count(distinct(GroupLogs.chat_id))).scalar()
    finally:
        SESSION.close()


def migrate_chat(old_chat_id, new_chat_id):
    with LOGS_INSERTION_LOCK:
        old_key = str(old_chat_id)
        new_key = str(new_chat_id)
        try:
            chat = SESSION.query(GroupLogs).get(old_key)
            if chat:
                chat.chat_id = new_key
                SESSION.add(chat)
                if old_key in CHANNELS:
                    CHANNELS[new_key] = CHANNELS.pop(old_key)

            SESSION.commit()
        finally:
            SESSION.close()


def __load_log_channels():
    global CHANNELS
    try:
        all_chats = SESSION.query(GroupLogs).all()
        CHANNELS = {
            str(chat.chat_id): str(chat.log_channel) for chat in all_chats
        }
    finally:
        SESSION.close()

__load_log_channels()