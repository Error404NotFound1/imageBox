from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List
import uuid


def _now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


class MessageType(Enum):
    USER = "user"
    STATUS = "status"
    IMAGE = "image"
    ERROR = "error"


@dataclass
class Message:
    message_id: str
    message_type: MessageType
    text: str = ""
    image_path: str = ""
    created_at: str = field(default_factory=_now_iso)

    @staticmethod
    def user(text: str) -> "Message":
        return Message(message_id=uuid.uuid4().hex, message_type=MessageType.USER, text=text)

    @staticmethod
    def status(text: str) -> "Message":
        return Message(message_id=uuid.uuid4().hex, message_type=MessageType.STATUS, text=text)

    @staticmethod
    def image(image_path: str) -> "Message":
        return Message(message_id=uuid.uuid4().hex, message_type=MessageType.IMAGE, image_path=image_path)

    @staticmethod
    def error(text: str) -> "Message":
        return Message(message_id=uuid.uuid4().hex, message_type=MessageType.ERROR, text=text)

    def to_dict(self) -> dict:
        return {
            "message_id": self.message_id,
            "message_type": self.message_type.value,
            "text": self.text,
            "image_path": self.image_path,
            "created_at": self.created_at,
        }

    @staticmethod
    def from_dict(data: dict) -> "Message":
        message_type = MessageType(data.get("message_type", MessageType.STATUS.value))
        return Message(
            message_id=data.get("message_id", uuid.uuid4().hex),
            message_type=message_type,
            text=data.get("text", ""),
            image_path=data.get("image_path", ""),
            created_at=data.get("created_at", _now_iso()),
        )


@dataclass
class Session:
    session_id: str
    title: str
    created_at: str = field(default_factory=_now_iso)
    updated_at: str = field(default_factory=_now_iso)
    is_busy: bool = False
    messages: List[Message] = field(default_factory=list)

    @staticmethod
    def create(title: str) -> "Session":
        now = _now_iso()
        return Session(session_id=uuid.uuid4().hex, title=title, created_at=now, updated_at=now)

    def touch(self) -> None:
        self.updated_at = _now_iso()

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "is_busy": self.is_busy,
            "messages": [message.to_dict() for message in self.messages],
        }

    @staticmethod
    def from_dict(data: dict) -> "Session":
        messages = [Message.from_dict(item) for item in data.get("messages", [])]
        return Session(
            session_id=data.get("session_id", uuid.uuid4().hex),
            title=data.get("title", "New Session"),
            created_at=data.get("created_at", _now_iso()),
            updated_at=data.get("updated_at", _now_iso()),
            is_busy=bool(data.get("is_busy", False)),
            messages=messages,
        )
