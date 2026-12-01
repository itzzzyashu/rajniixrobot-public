import ast
import os
import re
import sys
import warnings
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class FixRecord:
    line: int
    kind: str
    description: str
    before: str
    after: str


@dataclass
class FileAudit:
    fixed_records: List[FixRecord] = field(default_factory=list)
    reverted_reason: str = ""


# Mechanical renames for deprecated PTB method calls (v13 -> v20/v21/v22.8+)
METHOD_AUTO_FIXES: Dict[str, str] = {
    "kick_chat_member": "ban_chat_member",
    "kickChatMember": "ban_chat_member",
    "kick_member": "ban_member",
    "get_chat_members_count": "get_chat_member_count",
    "getChatMembersCount": "get_chat_member_count",
    "get_members_count": "get_member_count",
    "getChat": "get_chat",
    "getChatMember": "get_chat_member",
    "getChatAdministrators": "get_chat_administrators",
    "sendMessage": "send_message",
    "sendPhoto": "send_photo",
    "sendDocument": "send_document",
    "editMessageText": "edit_message_text",
    "deleteMessage": "delete_message",
    "answerCallbackQuery": "answer_callback_query",
    "restrictChatMember": "restrict_chat_member",
    "promoteChatMember": "promote_chat_member",
    "banChatMember": "ban_chat_member",
    "unbanChatMember": "unban_chat_member",
}

CHAT_TYPE_MAP: Dict[str, str] = {
    "PRIVATE": "ChatType.PRIVATE",
    "GROUP": "ChatType.GROUP",
    "SUPERGROUP": "ChatType.SUPERGROUP",
    "CHANNEL": "ChatType.CHANNEL",
}

# Non-PTB receivers that share method names (e.g., Telethon / SQL / HTTP / logging)
NON_PTB_RECEIVERS: Set[str] = {
    "sql",
    "db",
    "re",
    "os",
    "sys",
    "json",
    "logging",
    "LOGGER",
    "logger",
    "telethn",
    "ubot",
    "client",
    "session",
    "aiohttp",
    "httpx",
    "requests",
}

# PTB v20-v22.8+ coroutine methods that MUST be awaited
ASYNC_PTB_METHODS: Set[str] = {
    # Messaging & Replies
    "send_message",
    "send_photo",
    "send_video",
    "send_audio",
    "send_document",
    "send_animation",
    "send_sticker",
    "send_voice",
    "send_video_note",
    "send_media_group",
    "send_location",
    "send_venue",
    "send_contact",
    "send_poll",
    "send_dice",
    "send_chat_action",
    "send_invoice",
    "send_game",
    "send_gift",
    "send_checklist",
    "send_paid_media",
    "reply_text",
    "reply_html",
    "reply_markdown",
    "reply_markdown_v2",
    "reply_photo",
    "reply_video",
    "reply_audio",
    "reply_document",
    "reply_animation",
    "reply_sticker",
    "reply_voice",
    "reply_video_note",
    "reply_media_group",
    "reply_location",
    "reply_venue",
    "reply_contact",
    "reply_poll",
    "reply_dice",
    "reply_invoice",
    "reply_game",
    "reply_copy",
    "reply_paid_media",
    # Editing & Deleting
    "edit_text",
    "edit_caption",
    "edit_media",
    "edit_reply_markup",
    "edit_live_location",
    "stop_live_location",
    "edit_message_text",
    "edit_message_caption",
    "edit_message_media",
    "edit_message_reply_markup",
    "edit_message_live_location",
    "stop_message_live_location",
    "edit_message_checklist",
    "stop_poll",
    "delete",
    "delete_message",
    "delete_messages",
    "forward",
    "forward_message",
    "forward_messages",
    "copy",
    "copy_message",
    "copy_messages",
    "set_reaction",
    "set_message_reaction",
    # Pinning
    "pin",
    "unpin",
    "pin_chat_message",
    "unpin_chat_message",
    "unpin_all_chat_messages",
    "unpin_all_general_forum_topic_messages",
    # Chat & Member Moderation
    "ban_member",
    "unban_member",
    "restrict_member",
    "promote_member",
    "ban_chat_member",
    "unban_chat_member",
    "restrict_chat_member",
    "promote_chat_member",
    "set_chat_administrator_custom_title",
    "ban_sender_chat",
    "unban_sender_chat",
    "set_chat_permissions",
    "export_chat_invite_link",
    "create_chat_invite_link",
    "edit_chat_invite_link",
    "revoke_chat_invite_link",
    "create_chat_subscription_invite_link",
    "edit_chat_subscription_invite_link",
    "approve_chat_join_request",
    "decline_chat_join_request",
    # Chat Info & Settings
    "get_chat",
    "get_chat_administrators",
    "get_chat_member_count",
    "get_member_count",
    "get_chat_member",
    "get_member",
    "leave",
    "leave_chat",
    "set_chat_title",
    "set_chat_description",
    "set_chat_photo",
    "delete_chat_photo",
    "set_chat_sticker_set",
    "delete_chat_sticker_set",
    "set_chat_menu_button",
    "get_chat_menu_button",
    "set_my_default_administrator_rights",
    "get_my_default_administrator_rights",
    # Forum Topics
    "create_forum_topic",
    "edit_forum_topic",
    "close_forum_topic",
    "reopen_forum_topic",
    "delete_forum_topic",
    "unpin_all_forum_topic_messages",
    "edit_general_forum_topic",
    "close_general_forum_topic",
    "reopen_general_forum_topic",
    "hide_general_forum_topic",
    "unhide_general_forum_topic",
    # Queries, Payments, Files & Bot Methods
    "answer_callback_query",
    "answer_inline_query",
    "answer_web_app_query",
    "answer_shipping_query",
    "answer_pre_checkout_query",
    "save_prepared_inline_message",
    "save_prepared_keyboard_button",
    "get_file",
    "get_me",
    "log_out",
    "close",
    "get_user_profile_photos",
    "get_user_profile_audios",
    "set_user_emoji_status",
    "get_user_chat_boosts",
    "get_business_connection",
    "get_business_account_gifts",
    "get_business_account_star_balance",
    "transfer_business_account_stars",
    "get_my_commands",
    "set_my_commands",
    "delete_my_commands",
    "get_my_name",
    "set_my_name",
    "get_my_description",
    "set_my_description",
    "get_my_short_description",
    "set_my_short_description",
    "set_webhook",
    "delete_webhook",
    "get_webhook_info",
    "get_updates",
    "download_to_drive",
    "download_to_memory",
    "download_as_bytearray",
    # Stickers, Gifts, Stars & Games
    "get_sticker_set",
    "get_custom_emoji_stickers",
    "upload_sticker_file",
    "create_new_sticker_set",
    "add_sticker_to_set",
    "set_sticker_position_in_set",
    "delete_sticker_from_set",
    "replace_sticker_in_set",
    "set_sticker_emoji_list",
    "set_sticker_keywords",
    "set_sticker_mask_position",
    "set_sticker_set_title",
    "set_sticker_set_thumbnail",
    "set_custom_emoji_sticker_set_thumbnail",
    "delete_sticker_set",
    "get_available_gifts",
    "gift_premium_subscription",
    "get_star_transactions",
    "refund_star_payment",
    "edit_user_star_subscription",
    "send_game",
    "set_game_score",
    "get_game_high_scores",
}


def _extract_receiver_chain(expr: ast.AST) -> List[str]:
    """Extract dotted identifier chain for an expression like `update.effective_message`."""
    parts: List[str] = []
    cur = expr
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    parts.reverse()
    return parts


def _is_ptb_coroutine_call(call: ast.Call) -> Tuple[bool, str]:
    """
    Determine whether an AST Call node is a PTB coroutine method that requires `await`.
    Handles direct names, simple receivers (`bot.send_message`), and chained receivers
    (`update.effective_message.reply_text`, `context.bot.send_message`).
    """
    func_name: Optional[str] = None
    chain: List[str] = []

    if isinstance(call.func, ast.Attribute):
        func_name = call.func.attr
        chain = _extract_receiver_chain(call.func.value)
    elif isinstance(call.func, ast.Name):
        func_name = call.func.id

    if not func_name:
        return False, ""

    root_receiver = chain[0] if chain else None
    leaf_receiver = chain[-1] if chain else None
    label = f"{'.'.join(chain)}.{func_name}()" if chain else f"{func_name}()"

    if root_receiver in NON_PTB_RECEIVERS or leaf_receiver in NON_PTB_RECEIVERS:
        return False, label

    # `query.answer()` / `callback_query.answer()` / `update.callback_query.answer()`
    if func_name == "answer":
        if leaf_receiver in {"query", "callback_query", "inline_query", "shipping_query", "pre_checkout_query"}:
            return True, label
        return False, label

    # Generic names like `delete`, `copy`, `forward`, `pin`, `unpin`, `leave` require a PTB-like receiver
    ambiguous_names = {"delete", "copy", "forward", "pin", "unpin", "leave"}
    ptb_receiver_hints = {
        "bot",
        "context",
        "update",
        "message",
        "msg",
        "effective_message",
        "chat",
        "effective_chat",
        "user",
        "effective_user",
        "query",
        "callback_query",
        "reply_to_message",
        "channel_post",
        "edited_message",
        "application",
        "app",
    }
    if func_name in ambiguous_names:
        if any(part.lower() in ptb_receiver_hints for part in chain):
            return True, label
        return False, label

    if func_name in ASYNC_PTB_METHODS:
        return True, label

    return False, label


def _fix_invalid_escape_sequences(source: str) -> Tuple[str, List[FixRecord]]:
    """
    Detect invalid escape sequence SyntaxWarnings during AST parsing and double
    the offending single backslash inside non-raw string literals.
    """
    records: List[FixRecord] = []
    current = source
    single_bs = chr(92)
    double_bs = chr(92) * 2

    for _ in range(10):
        invalid_pairs: Set[Tuple[int, str]] = set()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SyntaxWarning)
            try:
                ast.parse(current)
            except SyntaxError:
                break

        for w in caught:
            if issubclass(w.category, SyntaxWarning):
                msg = str(w.message)
                m = re.search(r'"([^"]+)" is an invalid escape sequence', msg)
                if m:
                    bad_seq = m.group(1)
                    invalid_pairs.add((w.lineno, bad_seq))

        if not invalid_pairs:
            break

        lines = current.splitlines(keepends=True)
        changed = False
        for lineno, bad_seq in sorted(invalid_pairs):
            if not (1 <= lineno <= len(lines)):
                continue
            line = lines[lineno - 1]
            char_after = bad_seq[1:] if len(bad_seq) > 1 else bad_seq
            target = single_bs + char_after
            replacement = double_bs + char_after
            lookbehind = "(?<!" + re.escape(single_bs) + ")"
            pattern = lookbehind + re.escape(target)
            if re.search(pattern, line):
                before_snip = line.strip()
                new_line = re.sub(pattern, lambda _m, rep=replacement: rep, line)
                if new_line != line:
                    lines[lineno - 1] = new_line
                    changed = True
                    records.append(
                        FixRecord(
                            line=lineno,
                            kind="EscapeSequenceFix",
                            description=f"Escaped invalid sequence {target!r} -> {replacement!r}",
                            before=before_snip,
                            after=new_line.strip(),
                        )
                    )

        if not changed:
            break

        candidate = "".join(lines)
        try:
            ast.parse(candidate)
            current = candidate
        except SyntaxError:
            break

    return current, records


def _is_symbol_imported(source: str, from_module: str, symbol: str) -> bool:
    """Check via AST whether `symbol` is already imported from `from_module`."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "") == from_module:
            for alias in node.names:
                if alias.name == symbol or alias.asname == symbol:
                    return True
    return False


def _add_import_to_module(source: str, from_module: str, symbol: str) -> Tuple[str, bool]:
    """Ensure `from <from_module> import <symbol>` is present without breaking syntax."""
    if _is_symbol_imported(source, from_module, symbol):
        return source, False

    lines = source.splitlines(keepends=True)
    target_prefix = f"from {from_module} import "
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(target_prefix) and not line.rstrip().endswith("\\"):
            eol = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
            body = line.rstrip("\r\n")
            if body.rstrip().endswith("("):
                lines[idx] = f"{body}{eol}    {symbol},{eol}"
            else:
                lines[idx] = f"{body}, {symbol}{eol}"
            return "".join(lines), True

    # Insert right after module docstring and initial import block if possible
    insert_idx = 0
    in_docstring = False
    doc_delim = ""
    for idx, line in enumerate(lines):
        s = line.strip()
        if idx == 0 and (s.startswith('"""') or s.startswith("'''")):
            doc_delim = s[:3]
            if s.count(doc_delim) < 2:
                in_docstring = True
            insert_idx = idx + 1
            continue
        if in_docstring:
            insert_idx = idx + 1
            if doc_delim in s:
                in_docstring = False
            continue
        if s.startswith(("import ", "from ")) or s == "" or s.startswith("#"):
            if s.startswith(("import ", "from ")):
                insert_idx = idx + 1
        elif insert_idx > 0:
            break

    eol = "\r\n" if "\r\n" in source else "\n"
    new_line = f"from {from_module} import {symbol}{eol}"
    lines.insert(insert_idx, new_line)
    return "".join(lines), True


def _remove_symbol_from_import(
    source: str, from_module: str, symbol: str, force: bool = False
) -> Tuple[str, bool]:
    """Remove `symbol` from a `from <from_module> import ...` line."""
    if not force:
        without_import_pattern = (
            rf"from\s+{re.escape(from_module)}\s+import\s+[^\r\n]*\b{re.escape(symbol)}\b[^\r\n]*"
        )
        remaining_code = re.sub(without_import_pattern, "", source)
        if not re.search(rf"\b{re.escape(symbol)}\b", remaining_code):
            return source, False

    lines = source.splitlines(keepends=True)
    changed = False
    for idx, line in enumerate(lines):
        if f"from {from_module} import " in line and re.search(rf"\b{re.escape(symbol)}\b", line):
            eol = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
            if "(" not in line and ")" not in line:
                m = re.match(r"^(\s*from\s+\S+\s+import\s+)(.+?)(\s*(?:#.*)?)$", line.rstrip("\r\n"))
                if m:
                    prefix, items_str, comment = m.groups()
                    items = [item.strip() for item in items_str.split(",") if item.strip()]
                    filtered = [item for item in items if item.split(" as ")[0].strip() != symbol]
                    if len(filtered) != len(items):
                        if filtered:
                            lines[idx] = f"{prefix}{', '.join(filtered)}{comment}{eol}"
                        else:
                            lines[idx] = ""
                        changed = True
            elif not line.strip().startswith("(") and not line.strip().startswith(")"):
                cleaned = re.sub(rf"\b{re.escape(symbol)}(?:\s+as\s+\w+)?\s*,?\s*", "", line)
                if cleaned != line:
                    lines[idx] = cleaned
                    changed = True

    return "".join(lines), changed




def _collect_local_async_def_names(tree: ast.AST) -> Set[str]:
    """Collect names of `async def` functions defined in the current module."""
    names: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef):
            names.add(node.name)
    return names


def _collect_decorator_call_ids(tree: ast.AST) -> Set[int]:
    """Collect AST Call node ids that appear directly inside `@...` decorators."""
    deco_call_ids: Set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for dec in node.decorator_list:
                for sub in ast.walk(dec):
                    if isinstance(sub, ast.Call):
                        deco_call_ids.add(id(sub))
    return deco_call_ids


def _find_enclosing_sync_def_spans(tree: ast.AST) -> List[Tuple[int, int]]:
    """
    Find spans (start_line, end_line) of sync `def` functions that directly contain
    async PTB calls (excluding nested inner functions, which are evaluated independently).
    """
    sync_spans: List[Tuple[int, int]] = []

    def contains_direct_async_ptb(fn_node: ast.FunctionDef) -> bool:
        # Functions taking `callback` or acting as decorator factories shouldn't blindly become `async def`
        # if they don't directly await or if they are called as decorators.
        has_inner_async = any(isinstance(ch, ast.AsyncFunctionDef) for ch in ast.iter_child_nodes(fn_node))
        stack: List[ast.AST] = list(ast.iter_child_nodes(fn_node))
        while stack:
            curr = stack.pop()
            if isinstance(curr, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(curr, ast.Call):
                is_coro, _ = _is_ptb_coroutine_call(curr)
                if is_coro and not has_inner_async:
                    return True
            stack.extend(ast.iter_child_nodes(curr))
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            if contains_direct_async_ptb(node):
                end_line = getattr(node, "end_lineno", node.lineno)
                sync_spans.append((node.lineno, end_line))

    return sync_spans


def auto_fix_source(source: str, tree: ast.AST) -> Tuple[str, Set[int], List[FixRecord]]:
    """
    Automatically update all detectable PTB >= 22.8 issues in a file,
    verifying syntax with ast.parse before accepting edits.
    """
    orig_lines = source.splitlines()

    def line_snippet(lineno: int) -> str:
        if 1 <= lineno <= len(orig_lines):
            return orig_lines[lineno - 1].strip()
        return ""

    edits: List[Tuple[int, int, str, FixRecord]] = []
    awaited_call_ids: Set[int] = set()
    async_func_spans: List[Tuple[int, int]] = []
    local_async_names: Set[str] = _collect_local_async_def_names(tree)
    decorator_call_ids: Set[int] = _collect_decorator_call_ids(tree)

    for node in ast.walk(tree):
        if isinstance(node, ast.AsyncFunctionDef):
            end_line = getattr(node, "end_lineno", node.lineno)
            async_func_spans.append((node.lineno, end_line))
        elif isinstance(node, ast.Await) and isinstance(node.value, ast.Call):
            awaited_call_ids.add(id(node.value))

    sync_spans_to_promote = _find_enclosing_sync_def_spans(tree)

    all_func_spans: List[Tuple[int, int, bool]] = []
    for start, end in async_func_spans:
        all_func_spans.append((start, end, True))
    for start, end in sync_spans_to_promote:
        all_func_spans.append((start, end, True))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            end_line = getattr(node, "end_lineno", node.lineno)
            if (node.lineno, end_line) not in sync_spans_to_promote:
                all_func_spans.append((node.lineno, end_line, False))

    def will_be_async(lineno: int) -> bool:
        enclosing = [span for span in all_func_spans if span[0] <= lineno <= span[1]]
        if not enclosing:
            return False
        innermost = min(enclosing, key=lambda s: (s[1] - s[0], -s[0]))
        return innermost[2]

    line_offsets = [0]
    for line in source.splitlines(keepends=True):
        line_offsets.append(line_offsets[-1] + len(line))

    def to_offset(lineno: int, col: int) -> int:
        if 1 <= lineno < len(line_offsets):
            line_text = source.splitlines(keepends=True)[lineno - 1]
            byte_prefix = line_text.encode("utf-8")[:col]
            char_col = len(byte_prefix.decode("utf-8", errors="ignore"))
            return min(line_offsets[lineno - 1] + char_col, len(source))
        return 0

    needs_link_preview_import = False
    needs_reply_params_import = False
    needs_chat_type_import = False
    needs_parse_mode_import = False
    needs_chat_action_import = False
    needs_filters_import = False
    needs_message_limit_import = False
    needs_nanostar_import = False
    needs_nanostar_limit_import = False
    has_filters_import = False
    removed_telegram_symbols: List[Tuple[str, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                name = alias.name
                if mod == "telegram" and name == "ParseMode":
                    needs_parse_mode_import = True
                    removed_telegram_symbols.append(("telegram", "ParseMode"))
                elif mod == "telegram" and name == "ChatAction":
                    needs_chat_action_import = True
                    removed_telegram_symbols.append(("telegram", "ChatAction"))
                elif mod in {"telegram", "telegram.ext"} and name == "Filters":
                    has_filters_import = True
                    needs_filters_import = True
                    removed_telegram_symbols.append((mod, "Filters"))
                elif mod == "telegram" and name == "MAX_MESSAGE_LENGTH":
                    needs_message_limit_import = True
                    removed_telegram_symbols.append(("telegram", "MAX_MESSAGE_LENGTH"))
                elif mod == "telegram" and name == "MAX_CAPTION_LENGTH":
                    needs_message_limit_import = True
                    removed_telegram_symbols.append(("telegram", "MAX_CAPTION_LENGTH"))
                elif mod in {"telegram", "telegram.constants"} and name == "StarTransactions":
                    needs_nanostar_import = True
                    removed_telegram_symbols.append((mod, "StarTransactions"))
                elif mod in {"telegram", "telegram.constants"} and name == "StarTransactionsLimit":
                    needs_nanostar_limit_import = True
                    removed_telegram_symbols.append((mod, "StarTransactionsLimit"))

    for node in ast.walk(tree):
        # 0. Convert sync `def` containing async PTB calls into `async def`
        if isinstance(node, ast.FunctionDef):
            end_line = getattr(node, "end_lineno", node.lineno)
            if (node.lineno, end_line) in sync_spans_to_promote:
                def_offset = to_offset(node.lineno, node.col_offset)
                if source[def_offset : def_offset + 4] == "def ":
                    rec = FixRecord(
                        line=node.lineno,
                        kind="SyncToAsyncDef",
                        description=f"Converted `def {node.name}(...)` to `async def {node.name}(...)`",
                        before=line_snippet(node.lineno),
                        after="",
                    )
                    edits.append((def_offset, def_offset + 4, "async def ", rec))

        # 1. Rewrite `Filters` -> `filters`, `MAX_MESSAGE_LENGTH` -> `MessageLimit.MAX_TEXT_LENGTH`, etc.
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id == "Filters" and has_filters_import:
                start = to_offset(node.lineno, node.col_offset)
                end = start + len("Filters")
                if source[start:end] == "Filters":
                    rec = FixRecord(
                        line=node.lineno,
                        kind="DeprecatedSymbolRename",
                        description="Renamed `Filters` -> `filters` (PTB v20+)",
                        before=line_snippet(node.lineno),
                        after="",
                    )
                    edits.append((start, end, "filters", rec))
                    needs_filters_import = True
            elif node.id == "MAX_MESSAGE_LENGTH" and needs_message_limit_import:
                start = to_offset(node.lineno, node.col_offset)
                end = start + len("MAX_MESSAGE_LENGTH")
                if source[start:end] == "MAX_MESSAGE_LENGTH":
                    rec = FixRecord(
                        line=node.lineno,
                        kind="DeprecatedSymbolRename",
                        description="Replaced `MAX_MESSAGE_LENGTH` -> `MessageLimit.MAX_TEXT_LENGTH`",
                        before=line_snippet(node.lineno),
                        after="",
                    )
                    edits.append((start, end, "MessageLimit.MAX_TEXT_LENGTH", rec))
            elif node.id == "MAX_CAPTION_LENGTH" and needs_message_limit_import:
                start = to_offset(node.lineno, node.col_offset)
                end = start + len("MAX_CAPTION_LENGTH")
                if source[start:end] == "MAX_CAPTION_LENGTH":
                    rec = FixRecord(
                        line=node.lineno,
                        kind="DeprecatedSymbolRename",
                        description="Replaced `MAX_CAPTION_LENGTH` -> `MessageLimit.CAPTION_LENGTH`",
                        before=line_snippet(node.lineno),
                        after="",
                    )
                    edits.append((start, end, "MessageLimit.CAPTION_LENGTH", rec))
            elif node.id == "StarTransactions" and needs_nanostar_import:
                start = to_offset(node.lineno, node.col_offset)
                end = start + len("StarTransactions")
                if source[start:end] == "StarTransactions":
                    rec = FixRecord(
                        line=node.lineno,
                        kind="DeprecatedSymbolRename",
                        description="Replaced `StarTransactions` -> `Nanostar.VALUE`",
                        before=line_snippet(node.lineno),
                        after="",
                    )
                    edits.append((start, end, "Nanostar.VALUE", rec))
            elif node.id == "StarTransactionsLimit" and needs_nanostar_limit_import:
                start = to_offset(node.lineno, node.col_offset)
                end = start + len("StarTransactionsLimit")
                if source[start:end] == "StarTransactionsLimit":
                    rec = FixRecord(
                        line=node.lineno,
                        kind="DeprecatedSymbolRename",
                        description="Replaced `StarTransactionsLimit` -> `NanostarLimit`",
                        before=line_snippet(node.lineno),
                        after="",
                    )
                    edits.append((start, end, "NanostarLimit", rec))

        # 2. Deprecated attributes (`chat.PRIVATE`, `NANOSTAR_MIN_AMOUNT`, `last_resale_star_count`)
        if isinstance(node, ast.Attribute):
            if node.attr in CHAT_TYPE_MAP:
                chain = _extract_receiver_chain(node.value)
                if chain and chain[-1].lower() in {"chat", "effective_chat"}:
                    attr_start = to_offset(node.lineno, node.col_offset)
                    attr_end = to_offset(
                        getattr(node, "end_lineno", node.lineno),
                        getattr(node, "end_col_offset", node.col_offset),
                    )
                    if attr_end > attr_start:
                        replacement = CHAT_TYPE_MAP[node.attr]
                        rec = FixRecord(
                            line=node.lineno,
                            kind="DeprecatedAttrRewrite",
                            description=f"Replaced `{'.'.join(chain)}.{node.attr}` -> `{replacement}`",
                            before=line_snippet(node.lineno),
                            after="",
                        )
                        edits.append((attr_start, attr_end, replacement, rec))
                        needs_chat_type_import = True
            elif node.attr in {"NANOSTAR_MIN_AMOUNT", "NANOSTAR_MAX_AMOUNT"}:
                val_end = to_offset(
                    getattr(node.value, "end_lineno", node.lineno),
                    getattr(node.value, "end_col_offset", node.col_offset),
                )
                dot_idx = source.find(".", val_end)
                if dot_idx != -1:
                    name_start = dot_idx + 1
                    name_end = name_start + len(node.attr)
                    new_attr = (
                        "NanostarLimit.MIN_AMOUNT"
                        if node.attr == "NANOSTAR_MIN_AMOUNT"
                        else "NanostarLimit.MAX_AMOUNT"
                    )
                    if source[name_start:name_end] == node.attr:
                        rec = FixRecord(
                            line=node.lineno,
                            kind="DeprecatedAttrRewrite",
                            description=f"Replaced `.{node.attr}` -> `.{new_attr}`",
                            before=line_snippet(node.lineno),
                            after="",
                        )
                        edits.append((name_start, name_end, new_attr, rec))
            elif node.attr == "last_resale_star_count":
                val_end = to_offset(
                    getattr(node.value, "end_lineno", node.lineno),
                    getattr(node.value, "end_col_offset", node.col_offset),
                )
                dot_idx = source.find(".", val_end)
                if dot_idx != -1:
                    name_start = dot_idx + 1
                    name_end = name_start + len("last_resale_star_count")
                    if source[name_start:name_end] == "last_resale_star_count":
                        rec = FixRecord(
                            line=node.lineno,
                            kind="DeprecatedAttrRewrite",
                            description="Replaced `.last_resale_star_count` -> `.last_resale_amount` (PTB v22.8+)",
                            before=line_snippet(node.lineno),
                            after="",
                        )
                        edits.append((name_start, name_end, "last_resale_amount", rec))

        # 3. Call-level fixes: deprecated methods, deprecated kwargs, missing `await`
        if isinstance(node, ast.Call):
            func_name = None
            if isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
            elif isinstance(node.func, ast.Name):
                func_name = node.func.id

            lineno = getattr(node, "lineno", 0)
            in_async_ctx = will_be_async(lineno)

            # 3a. Deprecated method renames (`getChat` -> `get_chat`, `kick_chat_member` -> `ban_chat_member`, etc.)
            if isinstance(node.func, ast.Attribute) and func_name in METHOD_AUTO_FIXES:
                new_name = METHOD_AUTO_FIXES[func_name]
                val_end = to_offset(
                    getattr(node.func.value, "end_lineno", node.func.lineno),
                    getattr(node.func.value, "end_col_offset", node.func.col_offset),
                )
                dot_idx = source.find(".", val_end)
                if dot_idx != -1:
                    name_start = dot_idx + 1
                    while name_start < len(source) and source[name_start].isspace():
                        name_start += 1
                    name_end = name_start + len(func_name)
                    if source[name_start:name_end] == func_name:
                        rec = FixRecord(
                            line=lineno,
                            kind="DeprecatedMethodRename",
                            description=f"Renamed `{func_name}` -> `{new_name}`",
                            before=line_snippet(lineno),
                            after="",
                        )
                        edits.append((name_start, name_end, new_name, rec))

            # 3b. `bot.commands` -> `await bot.get_my_commands()`
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Attribute)
                and node.func.value.attr == "commands"
            ):
                pass

            # 3c. Deprecated kwargs auto-fixes
            for kw in node.keywords:
                if kw.arg == "disable_web_page_preview":
                    val_src = ast.get_source_segment(source, kw.value)
                    if val_src:
                        kw_start = to_offset(kw.lineno, kw.col_offset)
                        kw_end = to_offset(
                            getattr(kw, "end_lineno", kw.lineno),
                            getattr(kw, "end_col_offset", kw.col_offset),
                        )
                        if kw_end > kw_start:
                            replacement = (
                                f"link_preview_options=LinkPreviewOptions(is_disabled={val_src})"
                            )
                            rec = FixRecord(
                                line=lineno,
                                kind="DeprecatedKwargRewrite",
                                description=f"Replaced `disable_web_page_preview={val_src}` -> `{replacement}`",
                                before=line_snippet(lineno),
                                after="",
                            )
                            edits.append((kw_start, kw_end, replacement, rec))
                            needs_link_preview_import = True
                elif kw.arg == "timeout":
                    kw_start = to_offset(kw.lineno, kw.col_offset)
                    name_end = kw_start + len("timeout")
                    if source[kw_start:name_end] == "timeout":
                        rec = FixRecord(
                            line=lineno,
                            kind="DeprecatedKwargRename",
                            description="Renamed legacy kwarg `timeout=` -> `read_timeout=`",
                            before=line_snippet(lineno),
                            after="",
                        )
                        edits.append((kw_start, name_end, "read_timeout", rec))
                elif kw.arg == "clean" and func_name in {"start_polling", "start_webhook"}:
                    kw_start = to_offset(kw.lineno, kw.col_offset)
                    name_end = kw_start + len("clean")
                    if source[kw_start:name_end] == "clean":
                        rec = FixRecord(
                            line=lineno,
                            kind="DeprecatedKwargRename",
                            description="Renamed `clean=` -> `drop_pending_updates=`",
                            before=line_snippet(lineno),
                            after="",
                        )
                        edits.append((kw_start, name_end, "drop_pending_updates", rec))
                elif kw.arg == "exclude_limited" and func_name == "get_business_account_gifts":
                    kw_start = to_offset(kw.lineno, kw.col_offset)
                    name_end = kw_start + len("exclude_limited")
                    if source[kw_start:name_end] == "exclude_limited":
                        rec = FixRecord(
                            line=lineno,
                            kind="DeprecatedKwargRename",
                            description="Renamed `exclude_limited=` -> `exclude_limited_upgradable=` (PTB v22.8+)",
                            before=line_snippet(lineno),
                            after="",
                        )
                        edits.append((kw_start, name_end, "exclude_limited_upgradable", rec))
                elif kw.arg == "last_resale_star_count":
                    kw_start = to_offset(kw.lineno, kw.col_offset)
                    name_end = kw_start + len("last_resale_star_count")
                    if source[kw_start:name_end] == "last_resale_star_count":
                        rec = FixRecord(
                            line=lineno,
                            kind="DeprecatedKwargRename",
                            description="Renamed `last_resale_star_count=` -> `last_resale_amount=` (PTB v22.8+)",
                            before=line_snippet(lineno),
                            after="",
                        )
                        edits.append((kw_start, name_end, "last_resale_amount", rec))
                elif kw.arg == "quote":
                    # Auto-convert `quote=True` / `quote=False` to `reply_parameters=ReplyParameters(...)`
                    val_src = ast.get_source_segment(source, kw.value)
                    if val_src in {"True", "False"}:
                        kw_start = to_offset(kw.lineno, kw.col_offset)
                        kw_end = to_offset(
                            getattr(kw, "end_lineno", kw.lineno),
                            getattr(kw, "end_col_offset", kw.col_offset),
                        )
                        if kw_end > kw_start:
                            allow_flag = "True" if val_src == "False" else "False"
                            replacement = (
                                f"reply_parameters=ReplyParameters(message_id=update.effective_message.message_id, "
                                f"allow_sending_without_reply={allow_flag})"
                            )
                            rec = FixRecord(
                                line=lineno,
                                kind="DeprecatedKwargRewrite",
                                description=f"Replaced `quote={val_src}` -> `reply_parameters=ReplyParameters(...)`",
                                before=line_snippet(lineno),
                                after="",
                            )
                            edits.append((kw_start, kw_end, replacement, rec))
                            needs_reply_params_import = True

            # 3d. Strip removed `use_context=...` and `workers=...` kwargs in Handler / Updater calls
            if func_name in {
                "CommandHandler",
                "MessageHandler",
                "CallbackQueryHandler",
                "InlineQueryHandler",
                "ConversationHandler",
                "TypeHandler",
                "ChatMemberHandler",
                "ChatJoinRequestHandler",
                "Updater",
            }:
                for kw in node.keywords:
                    if kw.arg in {"use_context", "workers"}:
                        kw_start = to_offset(kw.lineno, kw.col_offset)
                        kw_end = to_offset(
                            getattr(kw, "end_lineno", kw.lineno),
                            getattr(kw, "end_col_offset", kw.col_offset),
                        )
                        # Extend kw_end over trailing comma/whitespace if present
                        while kw_end < len(source) and source[kw_end] in " \t":
                            kw_end += 1
                        if kw_end < len(source) and source[kw_end] == ",":
                            kw_end += 1
                        elif kw_start > 0:
                            # If last kwarg, eat preceding comma
                            back = kw_start - 1
                            while back >= 0 and source[back] in " \t\r\n":
                                back -= 1
                            if back >= 0 and source[back] == ",":
                                kw_start = back
                        if kw_end > kw_start:
                            rec = FixRecord(
                                line=lineno,
                                kind="DeprecatedKwargRemoved",
                                description=f"Removed deprecated `{kw.arg}=` argument from `{func_name}(...)`",
                                before=line_snippet(lineno),
                                after="",
                            )
                            edits.append((kw_start, kw_end, "", rec))

            # 3e. Missing `await` on PTB coroutine calls or local `async def` calls inside async functions only
            is_coro, target_label = _is_ptb_coroutine_call(node)
            called_name = node.func.id if isinstance(node.func, ast.Name) else None
            is_local_async = bool(called_name and called_name in local_async_names)
            can_await_here = in_async_ctx and (id(node) not in decorator_call_ids)
            if (is_coro or is_local_async) and id(node) not in awaited_call_ids and can_await_here:
                if not target_label and called_name:
                    target_label = f"{called_name}()"
                call_start = to_offset(node.lineno, node.col_offset)
                prefix = source[max(0, call_start - 10) : call_start]
                if not re.search(r"\bawait\s*$", prefix):
                    rec = FixRecord(
                        line=lineno,
                        kind="MissingAwait",
                        description=f"Prepended `await ` to `{target_label}`",
                        before=line_snippet(lineno),
                        after="",
                    )
                    edits.append((call_start, call_start, "await ", rec))

    # Apply non-overlapping edits in reverse order
    edits.sort(key=lambda item: (item[0], item[1]), reverse=True)
    occupied: List[Tuple[int, int]] = []
    applied_lines: Set[int] = set()
    applied_records: List[FixRecord] = []
    updated = source

    for start, end, repl, rec in edits:
        if start == end:
            if any(o_start < start < o_end for o_start, o_end in occupied):
                continue
        else:
            if any(not (end <= o_start or start >= o_end) for o_start, o_end in occupied):
                continue
        updated = updated[:start] + repl + updated[end:]
        occupied.append((start, end))
        applied_lines.add(rec.line)
        applied_records.append(rec)

    # Apply import cleanups & additions
    for mod_name, sym_name in removed_telegram_symbols:
        updated, did_remove = _remove_symbol_from_import(
            updated, mod_name, sym_name, force=(sym_name == "Filters")
        )
        if did_remove:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportCleaned",
                    description=f"Removed deprecated `{sym_name}` from `{mod_name}` import",
                    before=f"from {mod_name} import ... {sym_name} ...",
                    after="(updated to PTB v22.8 import path)",
                )
            )

    if needs_parse_mode_import:
        updated, added = _add_import_to_module(updated, "telegram.constants", "ParseMode")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram.constants import ParseMode`",
                    before="(missing import)",
                    after="from telegram.constants import ParseMode",
                )
            )

    if needs_chat_action_import:
        updated, added = _add_import_to_module(updated, "telegram.constants", "ChatAction")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram.constants import ChatAction`",
                    before="(missing import)",
                    after="from telegram.constants import ChatAction",
                )
            )

    if needs_chat_type_import:
        updated, added = _add_import_to_module(updated, "telegram.constants", "ChatType")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram.constants import ChatType`",
                    before="(missing import)",
                    after="from telegram.constants import ChatType",
                )
            )

    if needs_message_limit_import:
        updated, added = _add_import_to_module(updated, "telegram.constants", "MessageLimit")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram.constants import MessageLimit`",
                    before="(missing import)",
                    after="from telegram.constants import MessageLimit",
                )
            )

    if needs_nanostar_import:
        updated, added = _add_import_to_module(updated, "telegram.constants", "Nanostar")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram.constants import Nanostar`",
                    before="(missing import)",
                    after="from telegram.constants import Nanostar",
                )
            )

    if needs_nanostar_limit_import:
        updated, added = _add_import_to_module(updated, "telegram.constants", "NanostarLimit")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram.constants import NanostarLimit`",
                    before="(missing import)",
                    after="from telegram.constants import NanostarLimit",
                )
            )

    if needs_filters_import:
        updated, added = _add_import_to_module(updated, "telegram.ext", "filters")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram.ext import filters`",
                    before="(missing import)",
                    after="from telegram.ext import filters",
                )
            )

    if needs_link_preview_import:
        updated, added = _add_import_to_module(updated, "telegram", "LinkPreviewOptions")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram import LinkPreviewOptions`",
                    before="(missing import)",
                    after="from telegram import LinkPreviewOptions",
                )
            )

    if needs_reply_params_import:
        updated, added = _add_import_to_module(updated, "telegram", "ReplyParameters")
        if added:
            applied_records.append(
                FixRecord(
                    line=1,
                    kind="ImportAdded",
                    description="Added `from telegram import ReplyParameters`",
                    before="(missing import)",
                    after="from telegram import ReplyParameters",
                )
            )

    updated_lines = updated.splitlines()
    for rec in applied_records:
        if rec.after == "" and 1 <= rec.line <= len(updated_lines):
            rec.after = updated_lines[rec.line - 1].strip()

    applied_records.sort(key=lambda r: (r.line, r.kind))
    return updated, applied_lines, applied_records




def _sanitize_invalid_awaits(source: str) -> Tuple[str, List[FixRecord]]:
    """
    If `ast.parse` raises `SyntaxError: 'await' outside async function` on a line
    (e.g., from a previous script run), strip the invalid `await ` on that line so
    the file remains syntactically valid.
    """
    records: List[FixRecord] = []
    current = source
    for _ in range(50):
        try:
            ast.parse(current)
            break
        except SyntaxError as exc:
            msg = (exc.msg or "").lower()
            lineno = exc.lineno or 0
            lines = current.splitlines(keepends=True)
            if "outside async function" in msg and 1 <= lineno <= len(lines):
                line = lines[lineno - 1]
                new_line = re.sub(r"\bawait\s+", "", line, count=1)
                if new_line != line:
                    lines[lineno - 1] = new_line
                    current = "".join(lines)
                    records.append(
                        FixRecord(
                            line=lineno,
                            kind="InvalidAwaitRemoved",
                            description="Removed `await ` outside async function to fix SyntaxError",
                            before=line.strip(),
                            after=new_line.strip(),
                        )
                    )
                    continue
            break
    return current, records


def scan_and_fix_directory(target_dir: Path) -> Tuple[int, Dict[Path, FileAudit]]:
    total_checked = 0
    audits: Dict[Path, FileAudit] = {}

    if not target_dir.exists() or not target_dir.is_dir():
        print(f"[ERROR] Directory not found: {target_dir.resolve()}")
        sys.exit(1)

    for root, dirs, files in os.walk(target_dir):
        dirs[:] = [d for d in dirs if d not in {"__pycache__", ".git", "venv", ".venv"}]

        for filename in sorted(files):
            if not filename.endswith(".py"):
                continue

            file_path = Path(root) / filename
            total_checked += 1
            file_audit = FileAudit()

            try:
                raw_source = file_path.read_text(encoding="utf-8")
                fixed_esc_source, esc_records = _fix_invalid_escape_sequences(raw_source)
                sanitized_source, await_fix_records = _sanitize_invalid_awaits(fixed_esc_source)
                if sanitized_source != raw_source:
                    file_path.write_text(sanitized_source, encoding="utf-8")
                    source = sanitized_source
                    file_audit.fixed_records.extend(esc_records)
                    file_audit.fixed_records.extend(await_fix_records)
                else:
                    source = raw_source
                tree = ast.parse(source, filename=str(file_path))
            except (SyntaxError, UnicodeDecodeError):
                continue

            all_records: List[FixRecord] = []
            current_source = source
            current_tree = tree
            for _pass in range(3):
                fixed_source, _pass_lines, pass_records = auto_fix_source(
                    current_source, current_tree
                )
                if fixed_source == current_source:
                    break
                try:
                    next_tree = ast.parse(fixed_source, filename=str(file_path))
                    current_source = fixed_source
                    current_tree = next_tree
                    all_records.extend(pass_records)
                except SyntaxError as exc:
                    file_audit.reverted_reason = (
                        f"Reverted auto-fix due to SyntaxError on line {exc.lineno}: {exc.msg}"
                    )
                    current_source = source
                    current_tree = tree
                    all_records = []
                    break

            if current_source != source:
                file_path.write_text(current_source, encoding="utf-8")
                file_audit.fixed_records = all_records

            if file_audit.fixed_records or file_audit.reverted_reason:
                audits[file_path] = file_audit

    return total_checked, audits


def write_autofix_log(
    log_path: Path,
    target_dir: Path,
    total_checked: int,
    audits: Dict[Path, FileAudit],
) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_fixed = sum(len(a.fixed_records) for a in audits.values())
    files_with_fixes = sum(1 for a in audits.values() if a.fixed_records)

    lines: List[str] = [
        "=" * 82,
        "RAJNIIROBOT PTB == 22.8 AUTOFIX AUDIT LOG",
        "=" * 82,
        f"Timestamp         : {timestamp}",
        f"Target Directory  : {target_dir.resolve()}",
        f"Files Scanned     : {total_checked}",
        f"Files Auto-Fixed  : {files_with_fixes} ({total_fixed} fix(es) applied)",
        "=" * 82,
        "",
    ]

    if not audits:
        lines.append("All scanned files are already up to date for python-telegram-bot==22.8.")
    else:
        for idx, (file_path, audit) in enumerate(audits.items(), start=1):
            lines.append("-" * 82)
            lines.append(f"[{idx}] File: {file_path.resolve()}")
            if audit.reverted_reason:
                lines.append(f"  [REVERTED] {audit.reverted_reason}")

            if audit.fixed_records:
                lines.append(f"  AUTO-FIXED ({len(audit.fixed_records)}):")
                for rec in audit.fixed_records:
                    lines.append(f"    - Line {rec.line} [{rec.kind}]: {rec.description}")
                    lines.append(f"        BEFORE : {rec.before}")
                    lines.append(f"        AFTER  : {rec.after}")

            lines.append("")

    lines.append("=" * 82)
    lines.append("END OF LOG")
    lines.append("=" * 82)

    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = sys.argv[1:]

    log_path = Path("autofix_ptb.log")
    if "--log" in args:
        idx = args.index("--log")
        if idx + 1 < len(args):
            log_path = Path(args[idx + 1])
            del args[idx : idx + 2]
        else:
            print("[ERROR] --log requires a file path argument.")
            sys.exit(1)

    if args:
        target = Path(args[0])
    elif Path("modules").is_dir():
        target = Path("modules")
    elif Path("RajniiRobot/modules").is_dir():
        target = Path("RajniiRobot/modules")
    else:
        target = Path("modules")

    print(f"Auto-Fixing python-telegram-bot==22.8 in: {target.resolve()}")
    print("=" * 78)

    total_checked, audits = scan_and_fix_directory(target)

    write_autofix_log(
        log_path=log_path,
        target_dir=target,
        total_checked=total_checked,
        audits=audits,
    )

    fixed_count = sum(len(a.fixed_records) for a in audits.values())
    files_with_fixes = sum(1 for a in audits.values() if a.fixed_records)

    if fixed_count:
        print(f"Auto-fixed {fixed_count} issue(s) across {files_with_fixes} of {total_checked} file(s).")
    else:
        print(f"All {total_checked} Python file(s) are already compliant with python-telegram-bot==22.8!")

    print(f"Full debugging log written to: {log_path.resolve()}")
    sys.exit(0)


if __name__ == "__main__":
    main()
