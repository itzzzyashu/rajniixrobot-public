import ast
import threading

from sqlalchemy import BIGINT, Boolean, Column, Integer, String, UnicodeText
from telegram.error import BadRequest, TelegramError

from RajniiRobot import RAJNI_PTB
from RajniiRobot.modules.sql import BASE, SESSION, engine


class Federations(BASE):
    __tablename__ = "feds"
    owner_id = Column(String(14))
    fed_name = Column(UnicodeText)
    fed_id = Column(UnicodeText, primary_key=True)
    fed_rules = Column(UnicodeText)
    fed_log = Column(UnicodeText)
    fed_users = Column(UnicodeText)

    def __init__(self, owner_id, fed_name, fed_id, fed_rules, fed_log, fed_users):
        self.owner_id = owner_id
        self.fed_name = fed_name
        self.fed_id = fed_id
        self.fed_rules = fed_rules
        self.fed_log = fed_log
        self.fed_users = fed_users


class ChatF(BASE):
    __tablename__ = "chat_feds"
    chat_id = Column(String(14), primary_key=True)
    chat_name = Column(UnicodeText)
    fed_id = Column(UnicodeText)

    def __init__(self, chat_id, chat_name, fed_id):
        self.chat_id = chat_id
        self.chat_name = chat_name
        self.fed_id = fed_id


class BansF(BASE):
    __tablename__ = "bans_feds"
    fed_id = Column(UnicodeText, primary_key=True)
    user_id = Column(String(14), primary_key=True)
    first_name = Column(UnicodeText, nullable=False)
    last_name = Column(UnicodeText)
    user_name = Column(UnicodeText)
    reason = Column(UnicodeText, default="")
    time = Column(Integer, default=0)

    def __init__(self, fed_id, user_id, first_name, last_name, user_name, reason, time):
        self.fed_id = fed_id
        self.user_id = user_id
        self.first_name = first_name
        self.last_name = last_name
        self.user_name = user_name
        self.reason = reason
        self.time = time


class FedsUserSettings(BASE):
    __tablename__ = "feds_settings"
    user_id = Column(BIGINT, primary_key=True)
    should_report = Column(Boolean, default=True)

    def __init__(self, user_id):
        self.user_id = user_id

    def __repr__(self):
        return f"<Feds report settings ({self.user_id})>"


class FedSubs(BASE):
    __tablename__ = "feds_subs"
    fed_id = Column(UnicodeText, primary_key=True)
    fed_subs = Column(UnicodeText, primary_key=True, nullable=False)

    def __init__(self, fed_id, fed_subs):
        self.fed_id = fed_id
        self.fed_subs = fed_subs

    def __repr__(self):
        return f"<Fed {self.fed_id} subscribes for {self.fed_subs}>"


Federations.__table__.create(bind=engine, checkfirst=True)
ChatF.__table__.create(bind=engine, checkfirst=True)
BansF.__table__.create(bind=engine, checkfirst=True)
FedsUserSettings.__table__.create(bind=engine, checkfirst=True)
FedSubs.__table__.create(bind=engine, checkfirst=True)

FEDS_LOCK = threading.RLock()
CHAT_FEDS_LOCK = threading.RLock()
FEDS_SETTINGS_LOCK = threading.RLock()
FEDS_SUBSCRIBER_LOCK = threading.RLock()

FEDERATION_BYNAME = {}
FEDERATION_BYOWNER = {}
FEDERATION_BYFEDID = {}

FEDERATION_CHATS = {}
FEDERATION_CHATS_BYID = {}

FEDERATION_BANNED_FULL = {}
FEDERATION_BANNED_USERID = {}

FEDERATION_NOTIFICATION = {}
FEDS_SUBSCRIBER = {}
MYFEDS_SUBSCRIBER = {}


def _parse_fusers(fusers_raw):
    outer = ast.literal_eval(fusers_raw) if isinstance(fusers_raw, str) else fusers_raw
    members_raw = outer.get("members", "[]")
    members = ast.literal_eval(members_raw) if isinstance(members_raw, str) else list(members_raw)
    owner = int(outer["owner"])
    return owner, list(members)


def get_fed_info(fed_id):
    get = FEDERATION_BYFEDID.get(str(fed_id))
    if get is None:
        return False
    return get


def get_fed_id(chat_id):
    get = FEDERATION_CHATS.get(str(chat_id))
    if get is None:
        return False
    return get["fid"]


def get_fed_name(chat_id):
    get = FEDERATION_CHATS.get(str(chat_id))
    if get is None:
        return False
    return get["chat_name"]


def get_user_fban(fed_id, user_id):
    if not FEDERATION_BANNED_FULL.get(fed_id):
        return False, False, False
    user_info = FEDERATION_BANNED_FULL[fed_id].get(str(user_id))
    if not user_info:
        return None, None, None
    return user_info["first_name"], user_info["reason"], user_info["time"]


def get_user_admin_fed_name(user_id):
    user_feds = []
    for f, fed_data in FEDERATION_BYFEDID.items():
        _, members = _parse_fusers(fed_data["fusers"])
        if int(user_id) in members:
            user_feds.append(fed_data["fname"])
    return user_feds


def get_user_owner_fed_name(user_id):
    user_feds = []
    for f, fed_data in FEDERATION_BYFEDID.items():
        owner, _ = _parse_fusers(fed_data["fusers"])
        if int(user_id) == owner:
            user_feds.append(fed_data["fname"])
    return user_feds


def get_user_admin_fed_full(user_id):
    user_feds = []
    for f, fed_data in FEDERATION_BYFEDID.items():
        _, members = _parse_fusers(fed_data["fusers"])
        if int(user_id) in members:
            user_feds.append({"fed_id": f, "fed": fed_data})
    return user_feds


def get_user_owner_fed_full(user_id):
    user_feds = []
    for f, fed_data in FEDERATION_BYFEDID.items():
        owner, _ = _parse_fusers(fed_data["fusers"])
        if int(user_id) == owner:
            user_feds.append({"fed_id": f, "fed": fed_data})
    return user_feds


def get_user_fbanlist(user_id):
    banlist = FEDERATION_BANNED_FULL
    user_name = ""
    fedname = []
    uid_str = str(user_id)
    for x in banlist:
        if banlist[x].get(uid_str):
            if user_name == "":
                user_name = banlist[x][uid_str].get("first_name")
            fedname.append([x, banlist[x][uid_str].get("reason")])
    return user_name, fedname


def new_fed(owner_id, fed_name, fed_id):
    with FEDS_LOCK:
        fusers_str = str({"owner": str(owner_id), "members": "[]"})
        fed = Federations(
            str(owner_id),
            fed_name,
            str(fed_id),
            "Rules is not set in this federation.",
            None,
            fusers_str,
        )
        SESSION.add(fed)
        SESSION.commit()

        FEDERATION_BYOWNER[str(owner_id)] = {
            "fid": str(fed_id),
            "fname": fed_name,
            "frules": "Rules is not set in this federation.",
            "flog": None,
            "fusers": fusers_str,
        }
        FEDERATION_BYFEDID[str(fed_id)] = {
            "owner": str(owner_id),
            "fname": fed_name,
            "frules": "Rules is not set in this federation.",
            "flog": None,
            "fusers": fusers_str,
        }
        FEDERATION_BYNAME[fed_name] = {
            "fid": str(fed_id),
            "owner": str(owner_id),
            "frules": "Rules is not set in this federation.",
            "flog": None,
            "fusers": fusers_str,
        }
        return fed


def del_fed(fed_id):
    with FEDS_LOCK:
        getfed = FEDERATION_BYFEDID.get(str(fed_id))
        if getfed is None:
            return False
        fid = str(fed_id)
        owner_id = getfed["owner"]
        fed_name = getfed["fname"]

        FEDERATION_BYOWNER.pop(owner_id, None)
        FEDERATION_BYFEDID.pop(fid, None)
        FEDERATION_BYNAME.pop(fed_name, None)

        if FEDERATION_CHATS_BYID.get(fid):
            for x in list(FEDERATION_CHATS_BYID[fid]):
                delchats = SESSION.query(ChatF).get(str(x))
                if delchats:
                    SESSION.delete(delchats)
                FEDERATION_CHATS.pop(str(x), None)
            SESSION.commit()
            FEDERATION_CHATS_BYID.pop(fid, None)

        getall = FEDERATION_BANNED_USERID.get(fid)
        if getall:
            for x in getall:
                banlist = SESSION.query(BansF).get((fid, str(x)))
                if banlist:
                    SESSION.delete(banlist)
            SESSION.commit()
        FEDERATION_BANNED_USERID.pop(fid, None)
        FEDERATION_BANNED_FULL.pop(fid, None)

        getsubs_all = MYFEDS_SUBSCRIBER.get(fid)
        if getsubs_all:
            for x in getsubs_all:
                getsubs = SESSION.query(FedSubs).get((fid, str(x)))
                if getsubs:
                    SESSION.delete(getsubs)
            SESSION.commit()
        FEDS_SUBSCRIBER.pop(fid, None)
        MYFEDS_SUBSCRIBER.pop(fid, None)

        curr = SESSION.query(Federations).get(fid)
        if curr:
            SESSION.delete(curr)
            SESSION.commit()
        return True


def rename_fed(fed_id, owner_id, newname):
    with FEDS_LOCK:
        fid = str(fed_id)
        fed = SESSION.query(Federations).get(fid)
        if not fed:
            return False
        fed.fed_name = newname
        SESSION.commit()

        oldname = FEDERATION_BYFEDID[fid]["fname"]
        tempdata = FEDERATION_BYNAME.pop(oldname)

        FEDERATION_BYOWNER[str(owner_id)]["fname"] = newname
        FEDERATION_BYFEDID[fid]["fname"] = newname
        FEDERATION_BYNAME[newname] = tempdata
        return True


def chat_join_fed(fed_id, chat_name, chat_id):
    with FEDS_LOCK:
        fid = str(fed_id)
        cid = str(chat_id)
        r = ChatF(cid, chat_name, fid)
        SESSION.add(r)
        FEDERATION_CHATS[cid] = {"chat_name": chat_name, "fid": fid}
        FEDERATION_CHATS_BYID.setdefault(fid, []).append(cid)
        SESSION.commit()
        return r


def search_fed_by_name(fed_name):
    allfed = FEDERATION_BYNAME.get(fed_name)
    if allfed is None:
        return False
    return allfed


def search_user_in_fed(fed_id, user_id):
    getfed = FEDERATION_BYFEDID.get(str(fed_id))
    if getfed is None:
        return False
    _, members = _parse_fusers(getfed["fusers"])
    return int(user_id) in members


def user_demote_fed(fed_id, user_id):
    with FEDS_LOCK:
        try:
            fid = str(fed_id)
            getfed = FEDERATION_BYFEDID.get(fid)
            if not getfed:
                return False
            owner_id = getfed["owner"]
            fed_name = getfed["fname"]
            fed_rules = getfed["frules"]
            fed_log = getfed["flog"]

            _, members = _parse_fusers(getfed["fusers"])
            if int(user_id) not in members:
                return False
            members.remove(int(user_id))

            fusers_str = str({"owner": str(owner_id), "members": str(members)})
            FEDERATION_BYOWNER[str(owner_id)]["fusers"] = fusers_str
            FEDERATION_BYFEDID[fid]["fusers"] = fusers_str
            FEDERATION_BYNAME[fed_name]["fusers"] = fusers_str

            fed = Federations(
                str(owner_id), fed_name, fid, fed_rules, fed_log, fusers_str
            )
            SESSION.merge(fed)
            SESSION.commit()
            return True
        finally:
            SESSION.close()


def user_join_fed(fed_id, user_id):
    with FEDS_LOCK:
        try:
            fid = str(fed_id)
            getfed = FEDERATION_BYFEDID.get(fid)
            if not getfed:
                return False
            owner_id = getfed["owner"]
            fed_name = getfed["fname"]
            fed_rules = getfed["frules"]
            fed_log = getfed["flog"]

            _, members = _parse_fusers(getfed["fusers"])
            if int(user_id) not in members:
                members.append(int(user_id))

            fusers_str = str({"owner": str(owner_id), "members": str(members)})
            FEDERATION_BYOWNER[str(owner_id)]["fusers"] = fusers_str
            FEDERATION_BYFEDID[fid]["fusers"] = fusers_str
            FEDERATION_BYNAME[fed_name]["fusers"] = fusers_str

            fed = Federations(
                str(owner_id), fed_name, fid, fed_rules, fed_log, fusers_str
            )
            SESSION.merge(fed)
            SESSION.commit()
            __load_all_feds_chats()
            return True
        finally:
            SESSION.close()


def chat_leave_fed(chat_id):
    with FEDS_LOCK:
        cid = str(chat_id)
        fed_info = FEDERATION_CHATS.get(cid)
        if fed_info is None:
            return False
        fed_id = fed_info["fid"]
        FEDERATION_CHATS.pop(cid, None)
        if str(fed_id) in FEDERATION_CHATS_BYID and cid in FEDERATION_CHATS_BYID[str(fed_id)]:
            FEDERATION_CHATS_BYID[str(fed_id)].remove(cid)

        curr = SESSION.query(ChatF).filter(ChatF.chat_id == cid).all()
        for row in curr:
            SESSION.delete(row)
        SESSION.commit()
        return True


def all_fed_chats(fed_id):
    with FEDS_LOCK:
        getfed = FEDERATION_CHATS_BYID.get(str(fed_id))
        return [] if getfed is None else getfed


def all_fed_users(fed_id):
    with FEDS_LOCK:
        getfed = FEDERATION_BYFEDID.get(str(fed_id))
        if getfed is None:
            return False
        fed_owner, fed_admins = _parse_fusers(getfed["fusers"])
        result = list(fed_admins)
        result.append(fed_owner)
        return result


def all_fed_members(fed_id):
    with FEDS_LOCK:
        getfed = FEDERATION_BYFEDID.get(str(fed_id))
        if getfed is None:
            return []
        _, fed_admins = _parse_fusers(getfed["fusers"])
        return fed_admins


def set_frules(fed_id, rules):
    with FEDS_LOCK:
        fid = str(fed_id)
        getfed = FEDERATION_BYFEDID.get(fid)
        if not getfed:
            return False
        owner_id = getfed["owner"]
        fed_name = getfed["fname"]
        fed_members = getfed["fusers"]
        fed_rules = str(rules)
        fed_log = getfed["flog"]

        FEDERATION_BYOWNER[str(owner_id)]["frules"] = fed_rules
        FEDERATION_BYFEDID[fid]["frules"] = fed_rules
        FEDERATION_BYNAME[fed_name]["frules"] = fed_rules

        fed = Federations(
            str(owner_id), fed_name, fid, fed_rules, fed_log, str(fed_members)
        )
        SESSION.merge(fed)
        SESSION.commit()
        return True


def get_frules(fed_id):
    with FEDS_LOCK:
        return FEDERATION_BYFEDID[str(fed_id)]["frules"]


def fban_user(fed_id, user_id, first_name, last_name, user_name, reason, time):
    with FEDS_LOCK:
        fid = str(fed_id)
        uid_str = str(user_id)
        existing = (
            SESSION.query(BansF)
            .filter(BansF.fed_id == fid, BansF.user_id == uid_str)
            .all()
        )
        for row in existing:
            SESSION.delete(row)

        entry = BansF(fid, uid_str, first_name, last_name, user_name, reason, time)
        SESSION.add(entry)
        try:
            SESSION.commit()
        except Exception:
            SESSION.rollback()
            return False
        __load_all_feds_banned()
        return entry


def multi_fban_user(
    multi_fed_id, multi_user_id, multi_first_name, multi_last_name, multi_user_name, multi_reason
):
    with FEDS_LOCK:
        counter = 0
        ban_time = 0
        for idx in range(len(multi_fed_id)):
            fid = str(multi_fed_id[idx])
            uid_str = str(multi_user_id[idx])
            first_name = multi_first_name[idx]
            last_name = multi_last_name[idx]
            user_name = multi_user_name[idx]
            reason = multi_reason[idx]

            existing = (
                SESSION.query(BansF)
                .filter(BansF.fed_id == fid, BansF.user_id == uid_str)
                .all()
            )
            for row in existing:
                SESSION.delete(row)

            entry = BansF(fid, uid_str, first_name, last_name, user_name, reason, ban_time)
            SESSION.add(entry)
            counter += 1

        try:
            SESSION.commit()
        except Exception:
            SESSION.rollback()
            return False
        __load_all_feds_banned()
        return counter


def un_fban_user(fed_id, user_id):
    with FEDS_LOCK:
        fid = str(fed_id)
        uid_str = str(user_id)
        existing = (
            SESSION.query(BansF)
            .filter(BansF.fed_id == fid, BansF.user_id == uid_str)
            .all()
        )
        if not existing:
            return False
        for row in existing:
            SESSION.delete(row)
        try:
            SESSION.commit()
        except Exception:
            SESSION.rollback()
            return False
        __load_all_feds_banned()
        return True


def get_fban_user(fed_id, user_id):
    fid = str(fed_id)
    list_fbanned = FEDERATION_BANNED_USERID.get(fid)
    if list_fbanned is None:
        FEDERATION_BANNED_USERID[fid] = []
    if int(user_id) in FEDERATION_BANNED_USERID[fid]:
        row = (
            SESSION.query(BansF)
            .filter(BansF.fed_id == fid, BansF.user_id == str(user_id))
            .first()
        )
        if row:
            return True, row.reason, row.time
    return False, None, None


def get_all_fban_users(fed_id):
    fid = str(fed_id)
    if FEDERATION_BANNED_USERID.get(fid) is None:
        FEDERATION_BANNED_USERID[fid] = []
    return FEDERATION_BANNED_USERID[fid]


def get_all_fban_users_target(fed_id, user_id):
    fid = str(fed_id)
    list_fbanned = FEDERATION_BANNED_FULL.get(fid)
    if not list_fbanned:
        return False
    return list_fbanned.get(str(user_id), False)


def get_all_fban_users_global():
    total = []
    for fid in list(FEDERATION_BANNED_USERID):
        for uid in FEDERATION_BANNED_USERID[fid]:
            total.append(uid)
    return total


def get_all_feds_users_global():
    return [FEDERATION_BYFEDID[x] for x in list(FEDERATION_BYFEDID)]


def search_fed_by_id(fed_id):
    get = FEDERATION_BYFEDID.get(str(fed_id))
    return False if get is None else get


def user_feds_report(user_id: int) -> bool:
    user_setting = FEDERATION_NOTIFICATION.get(str(user_id))
    if user_setting is None:
        return True
    return user_setting


def set_feds_setting(user_id: int, setting: bool):
    with FEDS_SETTINGS_LOCK:
        user_setting = SESSION.query(FedsUserSettings).get(int(user_id))
        if not user_setting:
            user_setting = FedsUserSettings(int(user_id))

        user_setting.should_report = bool(setting)
        FEDERATION_NOTIFICATION[str(user_id)] = bool(setting)
        SESSION.add(user_setting)
        SESSION.commit()


async def get_fed_log(fed_id):
    fed_setting = FEDERATION_BYFEDID.get(str(fed_id))
    if not fed_setting:
        return False
    flog = fed_setting.get("flog")
    if not flog:
        return False
    try:
        await RAJNI_PTB.bot.get_chat(flog)
    except (BadRequest, TelegramError):
        set_fed_log(fed_id, None)
        return False
    return flog


def set_fed_log(fed_id, chat_id):
    with FEDS_LOCK:
        fid = str(fed_id)
        getfed = FEDERATION_BYFEDID.get(fid)
        if not getfed:
            return False
        owner_id = getfed["owner"]
        fed_name = getfed["fname"]
        fed_members = getfed["fusers"]
        fed_rules = getfed["frules"]
        fed_log = None if chat_id is None else str(chat_id)

        FEDERATION_BYOWNER[str(owner_id)]["flog"] = fed_log
        FEDERATION_BYFEDID[fid]["flog"] = fed_log
        FEDERATION_BYNAME[fed_name]["flog"] = fed_log

        fed = Federations(
            str(owner_id), fed_name, fid, fed_rules, fed_log, str(fed_members)
        )
        SESSION.merge(fed)
        SESSION.commit()
        return True


def subs_fed(fed_id, my_fed):
    fid = str(fed_id)
    target = str(my_fed)
    if target in FEDS_SUBSCRIBER.get(fid, set()):
        return False
    with FEDS_SUBSCRIBER_LOCK:
        subsfed = FedSubs(fid, target)
        SESSION.merge(subsfed)
        SESSION.commit()
        FEDS_SUBSCRIBER.setdefault(fid, set()).add(target)
        MYFEDS_SUBSCRIBER.setdefault(target, set()).add(fid)
        return True


def unsubs_fed(fed_id, my_fed):
    fid = str(fed_id)
    target = str(my_fed)
    with FEDS_SUBSCRIBER_LOCK:
        try:
            getsubs = SESSION.query(FedSubs).get((fid, target))
            if getsubs:
                if fid in FEDS_SUBSCRIBER:
                    FEDS_SUBSCRIBER[fid].discard(target)
                if target in MYFEDS_SUBSCRIBER:
                    MYFEDS_SUBSCRIBER[target].discard(fid)
                SESSION.delete(getsubs)
                SESSION.commit()
                return True
            return False
        finally:
            SESSION.close()


def get_all_subs(fed_id):
    return FEDS_SUBSCRIBER.get(str(fed_id), set())


def get_spec_subs(fed_id, fed_target):
    subs = FEDS_SUBSCRIBER.get(str(fed_id), set())
    if not subs:
        return {}
    return str(fed_target) in subs


def get_mysubs(my_fed):
    return list(MYFEDS_SUBSCRIBER.get(str(my_fed), set()))


def get_subscriber(fed_id):
    return FEDS_SUBSCRIBER.get(str(fed_id), set())


def __load_all_feds():
    try:
        feds = SESSION.query(Federations).all()
        for x in feds:
            fid = str(x.fed_id)
            owner = str(x.owner_id)
            FEDERATION_BYOWNER[owner] = {
                "fid": fid,
                "fname": x.fed_name,
                "frules": x.fed_rules,
                "flog": x.fed_log,
                "fusers": str(x.fed_users),
            }
            FEDERATION_BYFEDID[fid] = {
                "owner": owner,
                "fname": x.fed_name,
                "frules": x.fed_rules,
                "flog": x.fed_log,
                "fusers": str(x.fed_users),
            }
            FEDERATION_BYNAME[x.fed_name] = {
                "fid": fid,
                "owner": owner,
                "frules": x.fed_rules,
                "flog": x.fed_log,
                "fusers": str(x.fed_users),
            }
    finally:
        SESSION.close()


def __load_all_feds_chats():
    global FEDERATION_CHATS, FEDERATION_CHATS_BYID
    try:
        qall = SESSION.query(ChatF).all()
        FEDERATION_CHATS = {}
        FEDERATION_CHATS_BYID = {}
        for x in qall:
            cid = str(x.chat_id)
            fid = str(x.fed_id)
            FEDERATION_CHATS[cid] = {
                "chat_name": x.chat_name,
                "fid": fid,
            }
            FEDERATION_CHATS_BYID.setdefault(fid, []).append(cid)
    finally:
        SESSION.close()


def __load_all_feds_banned():
    global FEDERATION_BANNED_USERID, FEDERATION_BANNED_FULL
    try:
        FEDERATION_BANNED_USERID = {}
        FEDERATION_BANNED_FULL = {}
        qall = SESSION.query(BansF).all()
        for x in qall:
            fid = str(x.fed_id)
            uid_str = str(x.user_id)
            uid_int = int(x.user_id)

            user_ids = FEDERATION_BANNED_USERID.setdefault(fid, [])
            if uid_int not in user_ids:
                user_ids.append(uid_int)

            FEDERATION_BANNED_FULL.setdefault(fid, {})[uid_str] = {
                "first_name": x.first_name,
                "last_name": x.last_name,
                "user_name": x.user_name,
                "reason": x.reason,
                "time": x.time,
            }
    finally:
        SESSION.close()


def __load_all_feds_settings():
    try:
        getuser = SESSION.query(FedsUserSettings).all()
        for x in getuser:
            FEDERATION_NOTIFICATION[str(x.user_id)] = bool(x.should_report)
    finally:
        SESSION.close()


def __load_feds_subscriber():
    global FEDS_SUBSCRIBER, MYFEDS_SUBSCRIBER
    try:
        subs_map = {}
        mysubs_map = {}
        all_fedsubs = SESSION.query(FedSubs).all()
        for x in all_fedsubs:
            fid = str(x.fed_id)
            target = str(x.fed_subs)
            subs_map.setdefault(fid, set()).add(target)
            mysubs_map.setdefault(target, set()).add(fid)
        FEDS_SUBSCRIBER = subs_map
        MYFEDS_SUBSCRIBER = mysubs_map
    finally:
        SESSION.close()


__load_all_feds()
__load_all_feds_chats()
__load_all_feds_banned()
__load_all_feds_settings()
__load_feds_subscriber()