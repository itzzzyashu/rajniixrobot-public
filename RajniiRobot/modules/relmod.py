import asyncio
import importlib
import os
import pathlib
import sys
import traceback
from typing import Iterable

from redis import StrictRedis
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import CallbackContext, CommandHandler

import RajniiRobot as robot_pkg
from RajniiRobot import (
    DEV_USERS,
    LOGGER,
    OWNER_ID,
    RAJNI_PTB,
    SUDO_USERS,
    close_aiohttp_session,
    close_http_client,
    init_aiohttp_session,
    init_arq_client,
    init_http_client,
)
from RajniiRobot.modules import ALL_MODULES

# Preserve handler tracking map across module reloads
_prev_relmod = sys.modules.get(__name__)
_MODULE_HANDLERS: dict[str, list[tuple[int, object]]] = (
    getattr(_prev_relmod, "_MODULE_HANDLERS", None)
    if _prev_relmod is not None and isinstance(getattr(_prev_relmod, "_MODULE_HANDLERS", None), dict)
    else {}
)

_ENV_STR_KEYS = (
    "TOKEN",
    "JOIN_LOGGER",
    "OWNER_USERNAME",
    "ARQ_API_URL",
    "ARQ_API_KEY",
    "GLOBAL_LOGS",
    "ERROR_LOGS",
    "URL",
    "API_ID",
    "API_HASH",
    "DATABASE_URL",
    "SQL_DATABASE",
    "DONATION_LINK",
    "BAN_STICKER",
    "TEMP_DOWNLOAD_DIRECTORY",
    "CASH_API_KEY",
    "TIME_API_KEY",
    "WALL_API",
    "REM_BG_API_KEY",
    "OPENWEATHERMAP_ID",
    "GENIUS_API_TOKEN",
    "MONGO_DB_URL",
    "REDIS_URL",
    "REDIS_ENDPOINT",
    "REDIS_PASSWORD",
    "UPDATES_LOGS",
    "SUPPORT_CHAT",
    "STRING_SESSION",
    "APP_ID",
    "APP_HASH",
    "MONGO_DB",
    "AI_API_URL",
    "AI_API_KEY",
    "BOT_NAME",
    "BOT_USERNAME",
    "BOT_START_GIF",
    "BOT_START_PIC",
    "SOURCE_CODE",
    "SPAMWATCH_SUPPORT_CHAT",
)

_ENV_INT_KEYS = (
    "OWNER_ID",
    "PORT",
    "BOT_ID",
    "REMINDER_LIMIT",
)

_ENV_BOOL_KEYS = (
    "INFOPIC",
    "WEBHOOK",
    "STRICT_GBAN",
    "ALLOW_EXCL",
    "ALLOW_CHATS",
)

_ENV_LIST_STR_KEYS = (
    "LOAD",
    "NO_LOAD",
)

_ENV_SET_INT_KEYS = (
    "SUDO_USERS",
    "DEV_USERS",
    "SUPPORT_USERS",
    "WHITELIST_USERS",
    "TIGER_USERS",
    "BL_CHATS",
)


def _is_privileged(user_id: int | None) -> bool:
    if user_id is None:
        return False
    allowed = set()
    if OWNER_ID:
        allowed.add(int(OWNER_ID))
    for grp in (DEV_USERS, SUDO_USERS):
        if grp:
            for uid in grp:
                try:
                    allowed.add(int(uid))
                except (ValueError, TypeError):
                    pass
    return int(user_id) in allowed


def _parse_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def _load_dotenv_file(override: bool = True) -> list[str]:
    base_dir = pathlib.Path(os.getcwd())
    candidates = [base_dir / ".env", base_dir / ".env.local"]
    loaded_files: list[str] = []

    for env_path in candidates:
        if not env_path.is_file():
            continue

        try:
            from dotenv import load_dotenv  # type: ignore

            load_dotenv(dotenv_path=env_path, override=override)
            loaded_files.append(env_path.name)
            continue
        except ImportError:
            pass

        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            if override or key not in os.environ:
                os.environ[key] = val
        loaded_files.append(env_path.name)

    return loaded_files


def reload_env() -> tuple[list[str], list[tuple[str, str]]]:
    reloaded: list[str] = []
    errors: list[tuple[str, str]] = []

    dotenv_files = _load_dotenv_file(override=True)
    reloaded.extend(dotenv_files)

    use_env = _parse_bool(os.getenv("ENV", ""))
    cfg_obj = None

    if not use_env:
        cfg_mod_name = "RajniiRobot.config"
        try:
            if cfg_mod_name in sys.modules:
                cfg_mod = importlib.reload(sys.modules[cfg_mod_name])
            else:
                cfg_mod = importlib.import_module(cfg_mod_name)
            cfg_obj = getattr(cfg_mod, "Config", None)
            reloaded.append("config")
        except Exception as exc:
            LOGGER.error("Failed reloading RajniiRobot.config: %s\n%s", exc, traceback.format_exc())
            errors.append(("config", str(exc)))

    updated_attrs = 0

    for key in _ENV_STR_KEYS:
        val = os.environ.get(key) if use_env else getattr(cfg_obj, key, os.environ.get(key))
        if val is not None:
            setattr(robot_pkg, key, val)
            updated_attrs += 1

    for key in _ENV_INT_KEYS:
        raw = os.environ.get(key) if use_env else getattr(cfg_obj, key, os.environ.get(key))
        if raw is not None and str(raw).strip() != "":
            try:
                setattr(robot_pkg, key, int(raw))
                updated_attrs += 1
            except (ValueError, TypeError) as exc:
                errors.append((key, f"invalid int: {exc}"))

    for key in _ENV_BOOL_KEYS:
        raw = os.environ.get(key) if use_env else getattr(cfg_obj, key, os.environ.get(key))
        if raw is not None:
            setattr(robot_pkg, key, _parse_bool(raw))
            updated_attrs += 1

    for key in _ENV_LIST_STR_KEYS:
        raw = os.environ.get(key) if use_env else getattr(cfg_obj, key, os.environ.get(key))
        if raw is not None:
            if isinstance(raw, (list, tuple, set)):
                setattr(robot_pkg, key, list(raw))
            else:
                setattr(robot_pkg, key, str(raw).split())
            updated_attrs += 1

    parsed_sets: dict[str, set[int]] = {}
    for key in _ENV_SET_INT_KEYS:
        raw = os.environ.get(key) if use_env else getattr(cfg_obj, key, os.environ.get(key))
        if raw is not None:
            try:
                if isinstance(raw, (list, tuple, set)):
                    parsed_sets[key] = {int(x) for x in raw}
                else:
                    parsed_sets[key] = {int(x) for x in str(raw).split()}
            except (ValueError, TypeError) as exc:
                errors.append((key, f"invalid int set: {exc}"))

    owner_id = getattr(robot_pkg, "OWNER_ID", None)
    if "SUDO_USERS" in parsed_sets or "DEV_USERS" in parsed_sets:
        dev_set = parsed_sets.get("DEV_USERS", set(getattr(robot_pkg, "DEV_USERS", [])))
        sudo_set = parsed_sets.get("SUDO_USERS", set(getattr(robot_pkg, "SUDO_USERS", [])))
        if owner_id is not None:
            dev_set.add(int(owner_id))
            sudo_set.add(int(owner_id))
        robot_pkg.DEV_USERS = list(dev_set)
        robot_pkg.SUDO_USERS = list(dev_set | sudo_set)
        updated_attrs += 2

    for key in ("SUPPORT_USERS", "WHITELIST_USERS", "TIGER_USERS", "BL_CHATS"):
        if key in parsed_sets:
            setattr(robot_pkg, key, list(parsed_sets[key]))
            updated_attrs += 1

    if not getattr(robot_pkg, "REDIS_URL", None):
        endpoint = getattr(robot_pkg, "REDIS_ENDPOINT", None)
        password = getattr(robot_pkg, "REDIS_PASSWORD", "") or ""
        if endpoint:
            robot_pkg.REDIS_URL = f"redis://:{password}@{endpoint}"

    if updated_attrs > 0:
        reloaded.append(f"vars({updated_attrs})")

    return reloaded, errors


def _extract_handler_module(handler) -> str | None:
    seen = set()
    candidates = [
        getattr(handler, "callback", None),
        getattr(handler, "func", None),
    ]
    queue = list(candidates)
    while queue:
        obj = queue.pop(0)
        if obj is None or id(obj) in seen:
            continue
        seen.add(id(obj))
        mod = getattr(obj, "__module__", None)
        if isinstance(mod, str) and mod.startswith("RajniiRobot.modules."):
            return mod
        for attr in ("__wrapped__", "func", "callback"):
            nxt = getattr(obj, attr, None)
            if nxt is not None and id(nxt) not in seen:
                queue.append(nxt)
    return None


def _sync_module_handlers(target_full_name: str | None = None) -> None:
    for group, handlers in list(RAJNI_PTB.handlers.items()):
        for h in list(handlers):
            mod_name = _extract_handler_module(h)
            if not mod_name or mod_name == __name__:
                continue
            if target_full_name is not None and mod_name != target_full_name:
                continue
            entries = _MODULE_HANDLERS.setdefault(mod_name, [])
            if (group, h) not in entries:
                entries.append((group, h))


def _detach_module_handlers(full_mod_name: str) -> int:
    _MODULE_HANDLERS.pop(full_mod_name, None)
    removed = 0
    for group, handlers in list(RAJNI_PTB.handlers.items()):
        for h in list(handlers):
            if _extract_handler_module(h) == full_mod_name:
                try:
                    handlers.remove(h)
                    removed += 1
                except ValueError:
                    pass
    return removed


def _get_main_module():
    return sys.modules.get("RajniiRobot.__main__") or sys.modules.get("__main__")


def _normalize_mod_name(name: str) -> str:
    cleaned = name.strip()
    if cleaned.startswith("RajniiRobot.modules."):
        cleaned = cleaned[len("RajniiRobot.modules.") :]
    if cleaned.endswith(".py"):
        cleaned = cleaned[:-3]
    return cleaned


def _rebuild_main_registries(target_modules: Iterable[str] | None = None) -> None:
    main_mod = _get_main_module()
    if main_mod is None:
        return

    imported = getattr(main_mod, "IMPORTED", None)
    migrateable = getattr(main_mod, "MIGRATEABLE", None)
    helpable = getattr(main_mod, "HELPABLE", None)
    stats = getattr(main_mod, "STATS", None)
    user_info = getattr(main_mod, "USER_INFO", None)
    data_import = getattr(main_mod, "DATA_IMPORT", None)
    data_export = getattr(main_mod, "DATA_EXPORT", None)
    chat_settings = getattr(main_mod, "CHAT_SETTINGS", None)
    user_settings = getattr(main_mod, "USER_SETTINGS", None)
    gdpr = getattr(main_mod, "GDPR", None)
    success_plugins = getattr(main_mod, "SUCCESS_PLUGINS", None)
    failed_plugins = getattr(main_mod, "FAILED_PLUGINS", None)

    if not isinstance(imported, dict):
        return

    if target_modules is None:
        modules_to_scan = list(ALL_MODULES)
        imported.clear()
        if isinstance(helpable, dict):
            helpable.clear()
        if isinstance(chat_settings, dict):
            chat_settings.clear()
        if isinstance(user_settings, dict):
            user_settings.clear()
        for lst in (
            migrateable,
            stats,
            user_info,
            data_import,
            data_export,
            gdpr,
            success_plugins,
            failed_plugins,
        ):
            if isinstance(lst, list):
                lst.clear()
    else:
        modules_to_scan = [_normalize_mod_name(m) for m in target_modules]
        reloaded_objs = {
            sys.modules.get(f"RajniiRobot.modules.{m}")
            for m in modules_to_scan
            if sys.modules.get(f"RajniiRobot.modules.{m}") is not None
        }
        for key in [k for k, v in imported.items() if v in reloaded_objs]:
            del imported[key]
        if isinstance(helpable, dict):
            for key in [k for k, v in helpable.items() if v in reloaded_objs]:
                del helpable[key]
        if isinstance(chat_settings, dict):
            for key in [k for k, v in chat_settings.items() if v in reloaded_objs]:
                del chat_settings[key]
        if isinstance(user_settings, dict):
            for key in [k for k, v in user_settings.items() if v in reloaded_objs]:
                del user_settings[key]
        for lst in (migrateable, stats, user_info, data_import, data_export, gdpr):
            if isinstance(lst, list):
                lst[:] = [item for item in lst if item not in reloaded_objs]
        if isinstance(success_plugins, list):
            for m in modules_to_scan:
                if m in success_plugins:
                    success_plugins.remove(m)
        if isinstance(failed_plugins, list):
            for m in modules_to_scan:
                if m in failed_plugins:
                    failed_plugins.remove(m)

    for module_name in modules_to_scan:
        full_name = f"RajniiRobot.modules.{module_name}"
        mod = sys.modules.get(full_name)
        if mod is None:
            if isinstance(failed_plugins, list) and module_name not in failed_plugins:
                failed_plugins.append(module_name)
            continue

        if isinstance(success_plugins, list) and module_name not in success_plugins:
            success_plugins.append(module_name)

        if not hasattr(mod, "__mod_name__"):
            mod.__mod_name__ = mod.__name__
        mod_key = str(mod.__mod_name__).lower()
        imported[mod_key] = mod

        if hasattr(mod, "__help__") and mod.__help__ and isinstance(helpable, dict):
            helpable[mod_key] = mod
        if hasattr(mod, "__migrate__") and isinstance(migrateable, list) and mod not in migrateable:
            migrateable.append(mod)
        if hasattr(mod, "__stats__") and isinstance(stats, list) and mod not in stats:
            stats.append(mod)
        if hasattr(mod, "__gdpr__") and isinstance(gdpr, list) and mod not in gdpr:
            gdpr.append(mod)
        if hasattr(mod, "__user_info__") and isinstance(user_info, list) and mod not in user_info:
            user_info.append(mod)
        if hasattr(mod, "__import_data__") and isinstance(data_import, list) and mod not in data_import:
            data_import.append(mod)
        if hasattr(mod, "__export_data__") and isinstance(data_export, list) and mod not in data_export:
            data_export.append(mod)
        if hasattr(mod, "__chat_settings__") and isinstance(chat_settings, dict):
            chat_settings[mod_key] = mod
        if hasattr(mod, "__user_settings__") and isinstance(user_settings, dict):
            user_settings[mod_key] = mod


def reload_modules(
    names: list[str] | None = None,
    *,
    skip_self: bool = True,
) -> tuple[list[str], list[tuple[str, str]]]:
    _sync_module_handlers()

    self_short = __name__.rsplit(".", 1)[-1]
    raw_targets = [_normalize_mod_name(n) for n in names] if names else list(ALL_MODULES)
    target_names = [
        n for n in raw_targets if not (skip_self and n == self_short)
    ]

    reloaded: list[str] = []
    errors: list[tuple[str, str]] = []

    for mod_name in target_names:
        full_name = f"RajniiRobot.modules.{mod_name}"
        _detach_module_handlers(full_name)
        try:
            if full_name in sys.modules:
                importlib.reload(sys.modules[full_name])
            else:
                importlib.import_module(full_name)
            _sync_module_handlers(full_name)
            reloaded.append(mod_name)
        except Exception as exc:
            LOGGER.error("Failed reloading module %s: %s\n%s", full_name, exc, traceback.format_exc())
            errors.append((mod_name, str(exc)))

    _rebuild_main_registries(target_names if names else None)
    return reloaded, errors


def reload_sql() -> tuple[list[str], list[tuple[str, str]]]:
    reloaded: list[str] = []
    errors: list[tuple[str, str]] = []

    sql_pkg_name = "RajniiRobot.modules.sql"
    sql_pkg = sys.modules.get(sql_pkg_name)
    submodules = sorted(
        name for name in sys.modules if name.startswith(sql_pkg_name + ".")
    )

    if sql_pkg is not None:
        session = getattr(sql_pkg, "SESSION", None)
        engine = getattr(sql_pkg, "engine", None)
        base = getattr(sql_pkg, "BASE", None)

        try:
            if session is not None and hasattr(session, "remove"):
                session.remove()
            elif session is not None and hasattr(session, "close"):
                session.close()
        except Exception as exc:
            LOGGER.warning("Error removing/closing SQL SESSION before reload: %s", exc)

        try:
            if engine is not None and hasattr(engine, "dispose"):
                engine.dispose()
        except Exception as exc:
            LOGGER.warning("Error disposing SQL engine before reload: %s", exc)

        try:
            metadata = getattr(base, "metadata", None)
            if metadata is not None:
                metadata.clear()
        except Exception as exc:
            LOGGER.warning("Error clearing SQL BASE.metadata before reload: %s", exc)

    for mod_name in submodules + ([sql_pkg_name] if sql_pkg_name in sys.modules else []):
        sys.modules.pop(mod_name, None)

    try:
        importlib.import_module(sql_pkg_name)
        reloaded.append("sql")
    except Exception as exc:
        LOGGER.error("Failed importing SQL package %s: %s\n%s", sql_pkg_name, exc, traceback.format_exc())
        errors.append((sql_pkg_name, str(exc)))
        return reloaded, errors

    for mod_name in submodules:
        try:
            importlib.import_module(mod_name)
            reloaded.append(mod_name.rsplit(".", 1)[-1])
        except Exception as exc:
            LOGGER.error("Failed reloading SQL module %s: %s\n%s", mod_name, exc, traceback.format_exc())
            errors.append((mod_name, str(exc)))

    return reloaded, errors


async def reload_redis_and_clients() -> tuple[list[str], list[tuple[str, str]]]:
    reloaded: list[str] = []
    errors: list[tuple[str, str]] = []

    redis_endpoint = getattr(robot_pkg, "REDIS_ENDPOINT", None)
    redis_password = getattr(robot_pkg, "REDIS_PASSWORD", None)
    redis_url = getattr(robot_pkg, "REDIS_URL", None)

    try:
        old_redis = getattr(robot_pkg, "REDIS", None)
        if old_redis is not None and hasattr(old_redis, "close"):
            with contextlib_suppress_close(old_redis):
                old_redis.close()
        if redis_endpoint:
            conn_url = f"redis://:{redis_password or ''}@{redis_endpoint}"
            new_redis = StrictRedis.from_url(conn_url, decode_responses=True)
            new_redis.ping()
            robot_pkg.REDIS = new_redis
            reloaded.append("redis")
        elif redis_url:
            new_redis = StrictRedis.from_url(redis_url, decode_responses=True)
            new_redis.ping()
            robot_pkg.REDIS = new_redis
            reloaded.append("redis")
        else:
            errors.append(("redis", "REDIS_ENDPOINT or REDIS_URL not configured"))
    except Exception as exc:
        LOGGER.error("Failed reloading Redis: %s\n%s", exc, traceback.format_exc())
        errors.append(("redis", str(exc)))

    try:
        await close_aiohttp_session()
        sess_res = await init_aiohttp_session()
        if sess_res.get("status") and sess_res.get("aiohttpsession") is not None:
            robot_pkg.aiohttpsession = sess_res["aiohttpsession"]
            reloaded.append("aiohttp")
            try:
                arq_client = await init_arq_client(sess_res["aiohttpsession"])
                robot_pkg.arq = arq_client
                reloaded.append("arq")
            except Exception as arq_exc:
                LOGGER.warning("ARQ re-init warning: %s", arq_exc)
                errors.append(("arq", str(arq_exc)))
        else:
            errors.append(("aiohttp", "init_aiohttp_session returned False"))
    except Exception as exc:
        LOGGER.error("Failed reloading aiohttp/ARQ: %s\n%s", exc, traceback.format_exc())
        errors.append(("aiohttp", str(exc)))

    try:
        await close_http_client()
        http_ok = await init_http_client()
        if http_ok:
            reloaded.append("httpx")
        else:
            errors.append(("httpx", "init_http_client returned False"))
    except Exception as exc:
        LOGGER.error("Failed reloading httpx: %s\n%s", exc, traceback.format_exc())
        errors.append(("httpx", str(exc)))

    return reloaded, errors


class contextlib_suppress_close:
    def __init__(self, obj):
        self.obj = obj

    def __enter__(self):
        return self.obj

    def __exit__(self, exc_type, exc_val, exc_tb):
        return True


async def relmod_cmd(update: Update, context: CallbackContext) -> None:
    msg = update.effective_message
    user = update.effective_user
    if msg is None:
        return

    if not _is_privileged(getattr(user, "id", None)):
        await msg.reply_text("This command is restricted to bot owners/admins.")
        return

    _sync_module_handlers()
    args = context.args or []
    scope = args[0].lower() if args else "all"
    specific_mods = [_normalize_mod_name(a) for a in args[1:]] if len(args) > 1 else None

    known_scopes = {
        "all",
        "env",
        "config",
        "redis",
        "clients",
        "net",
        "sql",
        "db",
        "modules",
        "mods",
        "plugins",
    }

    status_msg = await msg.reply_text(
        f"Reloading scope: <code>{scope}</code>...", parse_mode=ParseMode.HTML
    )

    lines: list[str] = []
    all_errors: list[tuple[str, str]] = []

    if scope in ("all", "env", "config"):
        e_ok, e_err = await asyncio.to_thread(reload_env)
        lines.append(f"<b>Env/Config reloaded:</b> {', '.join(e_ok) or 'none'}")
        all_errors.extend(e_err)

    if scope in ("all", "redis", "clients", "net"):
        r_ok, r_err = await reload_redis_and_clients()
        lines.append(f"<b>Clients/Redis reloaded:</b> {', '.join(r_ok) or 'none'}")
        all_errors.extend(r_err)

    if scope in ("all", "sql", "db"):
        s_ok, s_err = await asyncio.to_thread(reload_sql)
        lines.append(f"<b>SQL modules reloaded:</b> {len(s_ok)}")
        all_errors.extend(s_err)

    if scope in ("all", "modules", "mods", "plugins"):
        m_ok, m_err = await asyncio.to_thread(reload_modules, specific_mods, skip_self=True)
        lines.append(f"<b>Plugin modules reloaded:</b> {len(m_ok)}")
        all_errors.extend(m_err)
    elif scope not in known_scopes:
        single_mod = _normalize_mod_name(scope)
        m_ok, m_err = await asyncio.to_thread(
            reload_modules, [single_mod], skip_self=False
        )
        lines.append(f"<b>Module reloaded:</b> {', '.join(m_ok) or 'none'}")
        all_errors.extend(m_err)

    if all_errors:
        err_preview = "\n".join(f"• <code>{name}</code>: {err}" for name, err in all_errors[:10])
        lines.append(f"<b>Errors ({len(all_errors)}):</b>\n{err_preview}")
    else:
        lines.append("<b>Status:</b> Clean reload with 0 errors.")

    final_text = "\n".join(lines)
    if len(final_text) > 4000:
        final_text = final_text[:3990] + "..."

    await status_msg.edit_text(final_text, parse_mode=ParseMode.HTML)


_existing_relmod_handlers = [
    (grp, h)
    for grp, hlist in list(RAJNI_PTB.handlers.items())
    for h in hlist
    if _extract_handler_module(h) == __name__
]
for _grp, _h in _existing_relmod_handlers:
    try:
        RAJNI_PTB.handlers[_grp].remove(_h)
    except ValueError:
        pass

RAJNI_PTB.add_handler(CommandHandler("relmod", relmod_cmd))
__mod_name__ = "Reloader"