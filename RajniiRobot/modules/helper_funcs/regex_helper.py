from typing import Optional
import regex


def regex_searcher(regex_string: str, string: str, timeout: float = 6) -> Optional[regex.Match]:
    if not isinstance(regex_string, str) or not isinstance(string, str):
        return None
    try:
        return regex.search(regex_string, string, timeout=timeout)
    except (regex.error, TimeoutError, Exception):
        return None


def infinite_loop_check(regex_string: str) -> bool:
    if not isinstance(regex_string, str) or not regex_string:
        return False

    loop_matches = [
        r"\((.{1,}[\+\*]){1,}\)[\+\*].",
        r"[\(\[].{1,}\{\d(,)?\}[\)\]]\{\d(,)?\}",
        r"\(.{1,}\)\{.{1,}(,)?\}\(.*\)(\+|\*|\{.*\})",
    ]
    for pattern in loop_matches:
        try:
            if regex.search(pattern, regex_string):
                return True
        except regex.error:
            continue
    return False