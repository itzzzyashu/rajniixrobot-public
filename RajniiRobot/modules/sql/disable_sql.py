import threading

from sqlalchemy import Column, String, UnicodeText, distinct, func

from RajniiRobot.modules.sql import BASE, SESSION, engine


class Disable(BASE):
    __tablename__ = "disabled_commands"
    chat_id = Column(String(14), primary_key=True)
    command = Column(UnicodeText, primary_key=True)

    def __init__(self, chat_id, command):
        self.chat_id = str(chat_id)
        self.command = command

    def __repr__(self):
        return f"Disabled cmd {self.command} in {self.chat_id}"


Disable.__table__.create(bind=engine, checkfirst=True)
DISABLE_INSERTION_LOCK = threading.RLock()

DISABLED = {}


def disable_command(chat_id, disable):
    cmd = str(disable).lower()
    chat_key = str(chat_id)
    with DISABLE_INSERTION_LOCK:
        try:
            disabled = SESSION.query(Disable).get((chat_key, cmd))
            if not disabled:
                DISABLED.setdefault(chat_key, set()).add(cmd)
                SESSION.add(Disable(chat_key, cmd))
                SESSION.commit()
                return True
            return False
        finally:
            SESSION.close()


def enable_command(chat_id, enable):
    cmd = str(enable).lower()
    chat_key = str(chat_id)
    with DISABLE_INSERTION_LOCK:
        try:
            disabled = SESSION.query(Disable).get((chat_key, cmd))
            if disabled:
                chat_set = DISABLED.get(chat_key)
                if chat_set and cmd in chat_set:
                    chat_set.remove(cmd)

                SESSION.delete(disabled)
                SESSION.commit()
                return True
            return False
        finally:
            SESSION.close()


def is_command_disabled(chat_id, cmd):
    return str(cmd).lower() in DISABLED.get(str(chat_id), set())


def get_all_disabled(chat_id):
    return DISABLED.get(str(chat_id), set())


def num_chats():
    try:
        return SESSION.query(func.count(distinct(Disable.chat_id))).scalar()
    finally:
        SESSION.close()


def num_disabled():
    try:
        return SESSION.query(Disable).count()
    finally:
        SESSION.close()


def migrate_chat(old_chat_id, new_chat_id):
    old_key = str(old_chat_id)
    new_key = str(new_chat_id)
    with DISABLE_INSERTION_LOCK:
        try:
            chats = (
                SESSION.query(Disable)
                .filter(Disable.chat_id == old_key)
                .all()
            )
            for chat in chats:
                chat.chat_id = new_key
                SESSION.add(chat)

            if old_key in DISABLED:
                DISABLED[new_key] = DISABLED.pop(old_key)

            SESSION.commit()
        finally:
            SESSION.close()


def __load_disabled_commands():
    try:
        all_chats = SESSION.query(Disable).all()
        for chat in all_chats:
            DISABLED.setdefault(chat.chat_id, set()).add(str(chat.command).lower())
    finally:
        SESSION.close()


__load_disabled_commands()