import json
import logging
import traceback
import os
import sys
import time

import asyncio

# Ensure an event loop exists on the main thread for Python 3.14 compatibility 
# before any libraries (like Pyrogram via Python_ARQ) attempt to import-time bind.
try:
    asyncio.get_running_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

import telegram.ext as tg
from telegram import Chat
from telegram.request import HTTPXRequest
from telethon import TelegramClient, errors
from telethon.sessions import MemorySession, StringSession
from telethon.errors import PeerIdInvalidError, ChannelInvalidError
from telethon.tl.types import User, Chat as TeleChat, Channel
from motor.motor_asyncio import AsyncIOMotorClient
from odmantic import AIOEngine
from pymongo import MongoClient
from redis import StrictRedis
from Python_ARQ import ARQ
from aiohttp import ClientSession
from telegram.ext import Application, Defaults
from telegraph import Telegraph
from httpx import AsyncClient, Timeout

__version__ = "7.0"

StartTime = time.time()

def get_user_list(__init__, key):
    with open(f"{os.getcwd()}/RajniiRobot/{__init__}", "r") as json_file:
        return json.load(json_file)[key]


# Force UTF-8 encoding for Windows consoles to prevent UnicodeEncodeError with fancy log symbols
if sys.platform == "win32":
    import codecs
    try:
        sys.stdout = codecs.getwriter("utf-8")(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter("utf-8")(sys.stderr.buffer, 'strict')
    except Exception:
        pass


# Enable logging with UTF-8 encoding
logging.basicConfig(
    format='%(asctime)s • %(name)s | %(levelname)s : %(message)s',
    handlers=[
        logging.FileHandler('log.txt', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ],
    level=logging.INFO)


LOGGER = logging.getLogger(__name__)
# logging.getLogger('ptbcontrib.postgres_persistence.postgrespersistence').setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

# If version < 3.9, stop bot.
if sys.version_info[0] < 3 or sys.version_info[1] < 9:
    LOGGER.error("You MUST have a python version of at least 3.9! Multiple features depend on this. Quitting Deployment.",)
    sys.exit(1)


ENV = os.getenv("ENV", "").strip().lower() in {
    "1", "true", "yes", "on"
}

if ENV:
    TOKEN = os.environ.get("TOKEN")

    try:
        OWNER_ID = int(os.environ.get("OWNER_ID"))
    except ValueError:
        raise Exception("Your OWNER_ID env variable is not a valid integer.")

    JOIN_LOGGER = os.environ.get("JOIN_LOGGER")
    OWNER_USERNAME = os.environ.get("OWNER_USERNAME")

    try:
        SUDO_USERS = {int(x) for x in os.environ.get("SUDO_USERS", "").split()}
        DEV_USERS = {int(x) for x in os.environ.get("DEV_USERS", "").split()}
    except ValueError:
        raise Exception("Your sudo or dev users list does not contain valid integers.")

    try:
        SUPPORT_USERS = {
            int(x)
            for x in os.environ.get("SUPPORT_USERS", "").split()
        }
    except ValueError:
        raise Exception("Your support users list does not contain valid integers.")

    try:
        WHITELIST_USERS = {
            int(x)
            for x in os.environ.get("WHITELIST_USERS", "").split()
        }
    except ValueError:
        raise Exception("Your whitelisted users list does not contain valid integers.")

    try:
        TIGER_USERS = {
            int(x)
            for x in os.environ.get("TIGER_USERS", "").split()
        }
    except ValueError:
        raise Exception("Your scout users list does not contain valid integers.")
    ARQ_API_URL = os.getenv("ARQ_API_URL")
    ARQ_API_KEY = os.getenv("ARQ_API_KEY")
    INFOPIC = bool(os.environ.get("INFOPIC", False))  
    GLOBAL_LOGS = os.environ.get("GLOBAL_LOGS")  
    ERROR_LOGS = os.environ.get("ERROR_LOGS")  
    WEBHOOK = bool(os.environ.get("WEBHOOK", False))
    URL = os.environ.get("URL", "")  
    PORT = int(os.environ.get("PORT", 8443))
    CUSTOM_CMD = os.environ.get("CUSTOM_CMD", False)
    API_ID = os.environ.get("API_ID")  
    API_HASH = os.environ.get("API_HASH")  
    DATABASE_URL = os.environ.get("DATABASE_URL")  
    DONATION_LINK = os.environ.get("DONATION_LINK")  
    LOAD = os.environ.get("LOAD", "").split()  
    NO_LOAD = os.environ.get("NO_LOAD", "translation").split()  
    DEL_CMDS = bool(os.environ.get("DEL_CMDS", False))  
    STRICT_GBAN = bool(os.environ.get("STRICT_GBAN",False))  
    BAN_STICKER = os.environ.get("BAN_STICKER", "CAADAgADOwADPPEcAXkko5EB3YGYAg")  
    ALLOW_EXCL = os.environ.get("ALLOW_EXCL", False)  
    TEMP_DOWNLOAD_DIRECTORY = os.environ.get("TEMP_DOWNLOAD_DIRECTORY", "./")  
    CASH_API_KEY = os.environ.get("CASH_API_KEY")  
    TIME_API_KEY = os.environ.get("TIME_API_KEY")  
    WALL_API = os.environ.get("WALL_API")  
    REM_BG_API_KEY = os.environ.get("REM_BG_API_KEY")  
    OPENWEATHERMAP_ID = os.environ.get("OPENWEATHERMAP_ID", "")  
    GENIUS_API_TOKEN = os.environ.get("GENIUS_API_TOKEN")  
    MONGO_DB_URL = os.environ.get("MONGO_DB_URL")  
    REDIS_URL = os.environ.get("REDIS_URL")  
    UPDATES_LOGS = os.environ.get("UPDATES_LOGS") 
    SUPPORT_CHAT = os.environ.get("SUPPORT_CHAT")  
    STRING_SESSION = os.environ.get("STRING_SESSION")  
    APP_ID = os.environ.get("APP_ID")  
    APP_HASH = os.environ.get("APP_HASH")  
    ALLOW_CHATS = os.environ.get("ALLOW_CHATS", True)  
    DATABASE_NAME = os.environ.get("DATABASE_NAME", True)  
    BACKUP_PASS = os.environ.get("BACKUP_PASS", True)  
    MONGO_DB = "Cutiepii"
    BOT_API_FILE_URL = "https://api.telegram.org/file/bot"
    BOT_API_URL = "https://api.telegram.org/bot"
    BOT_ID = int(TOKEN.split(":")[0])
    HELP_IMG = os.environ.get("HELP_IMG", True)
    GROUP_START_IMG = os.environ.get("GROUP_START_IMG", True)

    try:
        BL_CHATS = {int(x) for x in os.environ.get("BL_CHATS", "").split()}
    except ValueError:
        raise Exception("Your blacklisted chats list does not contain valid integers.")

else:
    from .config import Config
    TOKEN = Config.TOKEN

    try:
        OWNER_ID = int(Config.OWNER_ID)
    except ValueError:
        raise Exception("Your OWNER_ID variable is not a valid integer.")

    try:
        REMINDER_LIMIT = int(os.environ.get("REMINDER_LIMIT", 20))
    except ValueError:
        raise Exception("Your REMINDER_LIMIT env variable is not a valid integer.")

    JOIN_LOGGER = Config.JOIN_LOGGER
    OWNER_USERNAME = Config.OWNER_USERNAME
    ALLOW_CHATS = Config.ALLOW_CHATS
    try:
        SUDO_USERS = {int(x) for x in Config.SUDO_USERS or []}
        DEV_USERS = {int(x) for x in Config.DEV_USERS or []}
    except ValueError:
        raise Exception("Your sudo or dev users list does not contain valid integers.")

    try:
        SUPPORT_USERS = {int(x) for x in Config.SUPPORT_USERS or []}
    except ValueError:
        raise Exception("Your support users list does not contain valid integers.")

    try:
        WHITELIST_USERS = {int(x) for x in Config.WHITELIST_USERS or []}
    except ValueError:
        raise Exception("Your whitelisted users list does not contain valid integers.")

    try:
        TIGER_USERS = {int(x) for x in Config.TIGER_USERS or []}
    except ValueError:
        raise Exception("Your tiger users list does not contain valid integers.")

    AI_API_URL = Config.AI_API_URL
    AI_API_KEY = Config.AI_API_KEY
    INFOPIC = Config.INFOPIC
    BOT_NAME = Config.BOT_NAME
    BOT_ID = Config.BOT_ID
    BOT_USERNAME = Config.BOT_USERNAME
    BOT_START_GIF = Config.BOT_START_GIF
    BOT_START_PIC = Config.BOT_START_PIC
    SOURCE_CODE = Config.SOURCE_CODE
    WEBHOOK = Config.WEBHOOK
    URL = Config.URL
    PORT = Config.PORT
    API_ID = Config.API_ID
    API_HASH = Config.API_HASH
    SQL_DATABASE = Config.SQL_DATABASE
    DONATION_LINK = Config.DONATION_LINK
    STRICT_GBAN = Config.STRICT_GBAN
    BAN_STICKER = Config.BAN_STICKER
    TEMP_DOWNLOAD_DIRECTORY = Config.TEMP_DOWNLOAD_DIRECTORY
    LOAD = Config.LOAD
    NO_LOAD = Config.NO_LOAD
    ARQ_API_URL = Config.ARQ_API_URL
    ARQ_API_KEY= Config.ARQ_API_KEY
    CASH_API_KEY = Config.CASH_API_KEY
    TIME_API_KEY = Config.TIME_API_KEY
    WALL_API = Config.WALL_API
    REDIS_ENDPOINT = Config.REDIS_ENDPOINT
    REDIS_PASSWORD = Config.REDIS_PASSWORD
    SUPPORT_CHAT = Config.SUPPORT_CHAT
    UPDATES_LOGS = Config.UPDATES_LOGS
    ERROR_LOGS = Config.ERROR_LOGS
    GLOBAL_LOGS = Config.GLOBAL_LOGS
    SPAMWATCH_SUPPORT_CHAT = Config.SPAMWATCH_SUPPORT_CHAT
    REM_BG_API_KEY = Config.REM_BG_API_KEY
    OPENWEATHERMAP_ID = Config.OPENWEATHERMAP_ID
    STRING_SESSION = Config.STRING_SESSION
    ALLOW_EXCL = Config.ALLOW_EXCL
    DEL_CMDS = Config.DEL_CMDS
    MONGO_DB = Config.MONGO_DB
    MONGO_DB_URL = Config.MONGO_DB_URL

    try:
        BL_CHATS = {int(x) for x in Config.BL_CHATS or []}
    except ValueError:
        raise Exception("Your blacklisted chats list does not contain valid integers.")

SUDO_USERS.add(OWNER_ID)
DEV_USERS.add(OWNER_ID)

# Credits Logger
LOGGER.info(f"[{BOT_NAME}] | Activating TUU • Project #C437 | Licensed Under GPLv3.")
LOGGER.info(f"[{BOT_NAME}] | [ACTIVATING #C437]: Initializing Required Clients")
LOGGER.info(f"""[{BOT_NAME}] | Project Maintained By:
• [github.com/TeamUltraUnion]
• (telegram.me/TeamUnixSystem)
\n""")

ACCESS_TOKEN = os.getenv("TELEGRAPH_ACCESS_TOKEN")
# Initialize Telegraph directly with the access token if present
telegraph = Telegraph(access_token=ACCESS_TOKEN)

if not ACCESS_TOKEN:
    try:
        account = telegraph.create_account(short_name="rajniixrobot")
        ACCESS_TOKEN = account.get("access_token")
        telegraph.access_token = ACCESS_TOKEN  # Ensure the instance has the token
        LOGGER.info(f"[{BOT_NAME}] | Telegraph account created.")
    except Exception as e:
        LOGGER.error(
            f"[{BOT_NAME}] | Telegraph account init failed\nError: {e}\n{traceback.format_exc()}"
        )

# Initializing Telethon Client 
try:
    telethn = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH)
    LOGGER.info(f"[{BOT_NAME}] | Initialized Telethon Client.")
except Exception as e:
    LOGGER.error(f"[{BOT_NAME}] | Initializing Telethon Client Failed\nError: {e}\n{traceback.format_exc()}")


# Initializing RAJNII_PTB
try:
    defaults = Defaults(block=False)
    request = HTTPXRequest(
        connect_timeout=30,
        read_timeout=30,
        write_timeout=30,
        pool_timeout=30,
        connection_pool_size=256,
    )
    get_updates_request = HTTPXRequest(
        connect_timeout=30,
        read_timeout=40,
        write_timeout=30,
        pool_timeout=30,
    )

    RAJNI_PTB = (
        Application.builder()
        .token(TOKEN)
        .request(request)
        .get_updates_request(get_updates_request)
        .defaults(defaults)
        .concurrent_updates(True)
        .build()
    )
    LOGGER.info(f"[{BOT_NAME}] | Initialized Telegram Bot Client.")
except Exception as e:
    LOGGER.error(
        f"[{BOT_NAME}] | Failed to initialize Telegram Bot Client.\n"
        f"Error: {e}\n{traceback.format_exc()}"
    )
    sys.exit(1)


# Global Network Session Variables
aiohttpsession: ClientSession | None = None
arq = None
http: AsyncClient | None = None


# Initialize aiohttp session
async def init_aiohttp_session():
    global aiohttpsession

    try:
        if aiohttpsession is None or aiohttpsession.closed:
            aiohttpsession = ClientSession()

        LOGGER.info(f"[{BOT_NAME}] | Initialized aiohttp session.")

        return {
            "status": True,
            "aiohttpsession": aiohttpsession,
        }

    except Exception as e:
        LOGGER.exception(
            f"[{BOT_NAME}] | Could not initialize aiohttp session: {e}"
        )
        return {"status": False}


# Close aiohttp session
async def close_aiohttp_session():
    global aiohttpsession

    try:
        if aiohttpsession is not None:
            if not aiohttpsession.closed:
                await aiohttpsession.close()

            aiohttpsession = None
            LOGGER.info(f"[{BOT_NAME}] | aiohttp session closed.")

        return {"status": True}

    except Exception as e:
        LOGGER.exception(
            f"[{BOT_NAME}] | Error closing aiohttp session: {e}"
        )
        return {"status": False}


# Initialize HTTPX client
async def init_http_client():
    global http

    try:
        if http is None or http.is_closed:
            http = AsyncClient(
                timeout=Timeout(20.0),
                http2=False,
            )

        LOGGER.info(f"[{BOT_NAME}] | HTTPX client initialized.")
        return True

    except Exception as e:
        LOGGER.exception(
            f"[{BOT_NAME}] | HTTPX initialization failed: {e}"
        )
        return False


# Close HTTPX client
async def close_http_client():
    global http

    try:
        if http is not None:
            if not http.is_closed:
                await http.aclose()

            http = None
            LOGGER.info(f"[{BOT_NAME}] | HTTPX client closed.")

    except Exception as e:
        LOGGER.exception(
            f"[{BOT_NAME}] | Error closing HTTPX client: {e}"
        )


# Initialize ARQ client
async def init_arq_client(session: ClientSession | None = None):
    global arq

    if session is None or session.closed:
        raise RuntimeError(
            "A valid aiohttp session is required before initializing ARQ."
        )

    if not ARQ_API_URL or not ARQ_API_KEY:
        raise RuntimeError(
            "ARQ_API_URL or ARQ_API_KEY is missing from configuration."
        )

    try:
        arq = ARQ(ARQ_API_URL, ARQ_API_KEY, session)

        LOGGER.info(f"[{BOT_NAME}] | ARQ client initialized successfully.")
        return arq

    except Exception as e:
        LOGGER.exception(
            f"[{BOT_NAME}] | ARQ initialization failed: {e}"
        )
        arq = None
        raise RuntimeError("ARQ initialization failed.") from e


# Initializing Telethon Userbot Client
ubot: TelegramClient | None = None
try:
    ubot = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH)
    LOGGER.info(f"[{BOT_NAME}] | Connected to {BOT_NAME}'s Userbot. (telegram.me/iKeshavVirmani)")
except Exception as e:
    LOGGER.error(
        f"[{BOT_NAME}] | Connection to {BOT_NAME}'s Userbot Failed. (telegram.me/iKeshavVirmani)\n"
        f"Error: {e}\n{traceback.format_exc()}"
    )

# Connecting to MongoDB Database
mongodb = None
motor = None
db = None
engine = None
try:
    mongodb = MongoClient(MONGO_DB_URL, 27017)[MONGO_DB]
    motor = AsyncIOMotorClient(MONGO_DB_URL)
    db = motor[MONGO_DB]
    engine = AIOEngine(motor, MONGO_DB)
    LOGGER.info(f"[{BOT_NAME}] | Connected to Database • Asia/Mumbai • MongoDB Database (NOSQL)")
except Exception as e:
    LOGGER.error(
        f"[{BOT_NAME}] | Connection to Database Failed • Asia/Mumbai • MongoDB Database (NOSQL)\n"
        f"Error: {e}\n{traceback.format_exc()}"
    )

# Connecting to Redis Database
REDIS = None
try:
    REDIS_URL = f"redis://:{REDIS_PASSWORD}@{REDIS_ENDPOINT}"
    REDIS = StrictRedis.from_url(REDIS_URL, decode_responses=True)
    REDIS.ping()
    LOGGER.info(f"[{BOT_NAME}] | Connected to Database • Data Center • Asia/Mumbai • Redis Database")
except Exception as e:
    LOGGER.error(
        f"[{BOT_NAME}] | Connection to Database Failed • Data Center • Asia/Mumbai • Redis Database\n"
        f"Error: {e}\n{traceback.format_exc()}"
    )

LOGGER.info(
    f"\n\n=======================================================\n"
    f"[{BOT_NAME}] | TUU | Initialization Completed\n"
    f"[{BOT_NAME}] | TUU | Visit @{UPDATES_LOGS} for Updates!!\n"
    f"=======================================================\n\n\n"
)

apps = [client for client in (globals().get("telethn"), ubot) if client is not None]


async def get_entity(client, entity):
    from telethon.errors import ChannelInvalidError, PeerIdInvalidError
    from telethon.tl.types import Channel, Chat, User

    entity_client = client
    if not isinstance(entity, (User, Chat, Channel)):
        try:
            entity = int(entity)
        except (ValueError, TypeError):
            entity = getattr(entity, "id", entity)

        try:
            entity = await client.get_entity(entity)
        except (PeerIdInvalidError, ChannelInvalidError, ValueError):
            for app_client in apps:
                if app_client != client:
                    try:
                        entity = await app_client.get_entity(entity)
                    except (PeerIdInvalidError, ChannelInvalidError, ValueError):
                        continue
                    else:
                        entity_client = app_client
                        break
            else:
                entity = await client.get_entity(entity)
                entity_client = client

    return entity, entity_client


SUDO_USERS = list(SUDO_USERS) + list(DEV_USERS)
DEV_USERS = list(DEV_USERS)
WHITELIST_USERS = list(WHITELIST_USERS)
SUPPORT_USERS = list(SUPPORT_USERS)
TIGER_USERS = list(TIGER_USERS)
ELEVATED_USERS_FILE = os.path.join(os.getcwd(), "RajniiRobot/elevated_users.json")

# Load at end to ensure all prev variables have been set
from RajniiRobot.modules.helper_funcs.handlers import CustomCommandHandler

CustomCommandHandler.has_args = True
tg.CommandHandler = CustomCommandHandler