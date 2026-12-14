import asyncio
import threading

from sqlalchemy import (
    BIGINT,
    Column,
    ForeignKey,
    Integer,
    String,
    UnicodeText,
    UniqueConstraint,
    func,
)
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot import BOT_ID, BOT_USERNAME
from RajniiRobot.modules.sql import BASE, SESSION, engine


class Users(BASE):
  __tablename__ = "users"
  user_id = Column(BIGINT, primary_key=True)
  username = Column(UnicodeText)

  def __init__(self, user_id, username=None):
    self.user_id = user_id
    self.username = username

  def __repr__(self):
    return f"<User {self.username} ({self.user_id})>"


class Chats(BASE):
  __tablename__ = "chats"
  chat_id = Column(String(32), primary_key=True)
  chat_name = Column(UnicodeText, nullable=False)

  def __init__(self, chat_id, chat_name):
    self.chat_id = str(chat_id)
    self.chat_name = chat_name

  def __repr__(self):
    return f"<Chat {self.chat_name} ({self.chat_id})>"


class ChatMembers(BASE):
  __tablename__ = "chat_members"
  priv_chat_id = Column(Integer, primary_key=True)
  chat = Column(
      String(32),
      ForeignKey("chats.chat_id", onupdate="CASCADE", ondelete="CASCADE"),
      nullable=False,
  )
  user = Column(
      BIGINT,
      ForeignKey("users.user_id", onupdate="CASCADE", ondelete="CASCADE"),
      nullable=False,
  )
  __table_args__ = (
      UniqueConstraint("chat", "user", name="_chat_members_uc"),
  )

  def __init__(self, chat, user):
    self.chat = str(chat)
    self.user = user

  def __repr__(self):
    return f"<ChatMember user_id={self.user} in chat_id={self.chat}>"


Users.__table__.create(bind=engine, checkfirst=True)
Chats.__table__.create(bind=engine, checkfirst=True)
ChatMembers.__table__.create(bind=engine, checkfirst=True)

INSERTION_LOCK = threading.RLock()


def _run_read(fn):
  """Run a synchronous read query safely and clean up the scoped session."""
  try:
    return fn()
  except SQLAlchemyError:
    SESSION.rollback()
    raise
  finally:
    SESSION.remove()


def ensure_bot_in_db():
  with INSERTION_LOCK:
    try:
      bot = Users(BOT_ID, BOT_USERNAME)
      SESSION.merge(bot)
      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def update_user(user_id, username, chat_id=None, chat_name=None):
  with INSERTION_LOCK:
    try:
      user = SESSION.get(Users, user_id)
      if not user:
        user = Users(user_id, username)
        SESSION.add(user)
        SESSION.flush()
      else:
        user.username = username

      if not chat_id or not chat_name:
        SESSION.commit()
        return

      chat_key = str(chat_id)
      chat = SESSION.get(Chats, chat_key)
      if not chat:
        chat = Chats(chat_key, chat_name)
        SESSION.add(chat)
        SESSION.flush()
      else:
        chat.chat_name = chat_name

      member = (
          SESSION.query(ChatMembers)
          .filter(
              ChatMembers.chat == chat.chat_id,
              ChatMembers.user == user.user_id,
          )
          .first()
      )
      if not member:
        chat_member = ChatMembers(chat.chat_id, user.user_id)
        SESSION.add(chat_member)

      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def get_userid_by_name(username):
  return await asyncio.to_thread(
      _run_read,
      lambda: (
          SESSION.query(Users)
          .filter(func.lower(Users.username) == username.lower())
          .all()
      ),
  )


async def get_name_by_userid(user_id):
  return await asyncio.to_thread(
      _run_read,
      lambda: SESSION.query(Users).filter(Users.user_id == int(user_id)).first(),
  )


async def get_chat_members(chat_id):
  return await asyncio.to_thread(
      _run_read,
      lambda: (
          SESSION.query(ChatMembers)
          .filter(ChatMembers.chat == str(chat_id))
          .all()
      ),
  )


async def get_all_chats():
  return await asyncio.to_thread(
      _run_read,
      lambda: SESSION.query(Chats).all(),
  )


async def get_all_users():
  return await asyncio.to_thread(
      _run_read,
      lambda: SESSION.query(Users).all(),
  )


async def get_user_num_chats(user_id):
  return await asyncio.to_thread(
      _run_read,
      lambda: (
          SESSION.query(ChatMembers)
          .filter(ChatMembers.user == int(user_id))
          .count()
      ),
  )


async def get_user_com_chats(user_id):
  def _query():
    chat_members = (
        SESSION.query(ChatMembers)
        .filter(ChatMembers.user == int(user_id))
        .all()
    )
    return [member.chat for member in chat_members]

  return await asyncio.to_thread(_run_read, _query)


async def num_chats():
  return await asyncio.to_thread(
      _run_read,
      lambda: SESSION.query(Chats).count(),
  )


async def num_users():
  return await asyncio.to_thread(
      _run_read,
      lambda: SESSION.query(Users).count(),
  )


def migrate_chat(old_chat_id, new_chat_id):
  with INSERTION_LOCK:
    try:
      old_key = str(old_chat_id)
      new_key = str(new_chat_id)

      chat = SESSION.get(Chats, old_key)
      if chat:
        chat.chat_id = new_key
      SESSION.flush()

      chat_members = (
          SESSION.query(ChatMembers).filter(ChatMembers.chat == old_key).all()
      )
      for member in chat_members:
        member.chat = new_key

      SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


def _del_user_sync(user_id):
  with INSERTION_LOCK:
    try:
      curr = SESSION.get(Users, user_id)
      if curr:
        SESSION.delete(curr)
        SESSION.commit()
        return True

      SESSION.query(ChatMembers).filter(ChatMembers.user == user_id).delete()
      SESSION.commit()
      return False
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


async def del_user(user_id):
  return await asyncio.to_thread(_del_user_sync, user_id)


def rem_chat(chat_id):
  with INSERTION_LOCK:
    try:
      chat = SESSION.get(Chats, str(chat_id))
      if chat:
        SESSION.delete(chat)
        SESSION.commit()
    except SQLAlchemyError:
      SESSION.rollback()
      raise
    finally:
      SESSION.remove()


ensure_bot_in_db()