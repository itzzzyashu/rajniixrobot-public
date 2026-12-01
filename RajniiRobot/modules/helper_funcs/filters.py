from telegram import Message
from telegram.ext import filters

from RajniiRobot import DEV_USERS, SUDO_USERS, SUPPORT_USERS


class CustomFilters:
    class _Supporters(filters.BaseFilter):
        def __init__(self):
            super().__init__(name="CustomFilters.support_filter")

        def filter(self, message: Message) -> bool:
            return bool(message.from_user and message.from_user.id in SUPPORT_USERS)

    support_filter = _Supporters()

    class _Sudoers(filters.BaseFilter):
        def __init__(self):
            super().__init__(name="CustomFilters.sudo_filter")

        def filter(self, message: Message) -> bool:
            return bool(message.from_user and message.from_user.id in SUDO_USERS)

    sudo_filter = _Sudoers()

    class _Developers(filters.BaseFilter):
        def __init__(self):
            super().__init__(name="CustomFilters.dev_filter")

        def filter(self, message: Message) -> bool:
            return bool(message.from_user and message.from_user.id in DEV_USERS)

    dev_filter = _Developers()

    class _MimeType(filters.BaseFilter):
        def __init__(self, mimetype: str):
            self.mime_type = mimetype
            super().__init__(name=f"CustomFilters.mime_type({self.mime_type})")

        def filter(self, message: Message) -> bool:
            return bool(
                message.document and message.document.mime_type == self.mime_type
            )

    mime_type = _MimeType

    class _HasText(filters.BaseFilter):
        def __init__(self):
            super().__init__(name="CustomFilters.has_text")

        def filter(self, message: Message) -> bool:
            return bool(
                message.text
                or message.sticker
                or message.photo
                or message.document
                or message.video
            )

    has_text = _HasText()

    class _IsAnonChannel(filters.BaseFilter):
        def __init__(self):
            super().__init__(name="CustomFilters.is_anon_channel")

        def filter(self, message: Message) -> bool:
            return bool(
                (message.from_user and message.from_user.id == 136817688)
                or (
                    message.sender_chat is not None
                    and message.sender_chat.type == "channel"
                )
            )

    is_anon_channel = _IsAnonChannel()