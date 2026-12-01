from typing import Optional

# Setting Message


def get_text(event) -> Optional[str]:
    """Extract argument text after a command from an event."""
    text_to_return = getattr(event, "raw_text", None)
    if not isinstance(text_to_return, str) or not text_to_return.strip():
        return None

    parts = text_to_return.lstrip().split(None, 1)
    if len(parts) < 2:
        return None

    args = parts[1].strip()
    return args if args else None