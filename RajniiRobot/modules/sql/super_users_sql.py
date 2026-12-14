from sqlalchemy import BigInteger, Column, String
from sqlalchemy.exc import SQLAlchemyError

from RajniiRobot.modules.sql import BASE, SESSION, engine


class SuperUsers(BASE):
  __tablename__ = "royals"

  user_id = Column(BigInteger, primary_key=True)
  role_name = Column(String(255))

  def __init__(self, user_id, role):
    self.user_id = user_id
    self.role_name = role

  def __repr__(self):
    return f"<superuser {self.user_id} with role {self.role_name}>"


SuperUsers.__table__.create(bind=engine, checkfirst=True)


def is_superuser(user_id: int, role: str = None):
  try:
    with SESSION() as local_session:
      obj = local_session.get(SuperUsers, int(user_id))
      if not obj:
        return False
      if role:
        return obj.role_name == role
      return True
  except SQLAlchemyError:
    SESSION.remove()
    raise


def get_superuser_role(user_id: int):
  try:
    with SESSION() as local_session:
      ret = local_session.get(SuperUsers, int(user_id))
      if ret:
        return ret.role_name
      return None
  except SQLAlchemyError:
    SESSION.remove()
    raise


def get_superusers(role: str = None):
  try:
    with SESSION() as local_session:
      if not role:
        return local_session.query(SuperUsers).all()
      return (
          local_session.query(SuperUsers)
          .filter(SuperUsers.role_name == role)
          .all()
      )
  except SQLAlchemyError:
    SESSION.remove()
    raise


def set_superuser_role(user_id: int, role: str):
  with SESSION() as local_session:
    try:
      ret = local_session.get(SuperUsers, int(user_id))
      if not ret:
        ret = SuperUsers(int(user_id), role)
        local_session.add(ret)
      else:
        ret.role_name = role
      local_session.commit()
    except SQLAlchemyError:
      local_session.rollback()
      raise


def remove_superuser(user_id: int):
  with SESSION() as local_session:
    try:
      ret = local_session.get(SuperUsers, int(user_id))
      if ret:
        local_session.delete(ret)
      local_session.commit()
    except SQLAlchemyError:
      local_session.rollback()
      raise