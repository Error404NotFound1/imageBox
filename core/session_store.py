import json
import os
from datetime import datetime
import uuid

from PySide6.QtCore import QStandardPaths

from core.models import Session


class SessionStore:
    def __init__(self) -> None:
        self._root_dir = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        self._sessions_path = os.path.join(self._root_dir, "sessions.json")
        self._images_root = os.path.join(self._root_dir, "images")
        os.makedirs(self._images_root, exist_ok=True)

    def load_sessions(self) -> list[Session]:
        if not os.path.exists(self._sessions_path):
            return []
        try:
            with open(self._sessions_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            return []

        sessions = []
        for item in data.get("sessions", []):
            sessions.append(Session.from_dict(item))
        return sessions

    def save_sessions(self, sessions: list[Session]) -> None:
        os.makedirs(self._root_dir, exist_ok=True)
        serializable = []
        for session in sessions:
            session_dict = session.to_dict()
            for message in session_dict.get("messages", []):
                image_path = message.get("image_path", "")
                if image_path and os.path.isabs(image_path):
                    message["image_path"] = self._to_relative_path(image_path)
            serializable.append(session_dict)

        payload = {"sessions": serializable}
        with open(self._sessions_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)

    def save_image(self, session_id: str, image_bytes: bytes, image_format: str) -> str:
        safe_format = image_format.lower().lstrip(".") or "png"
        session_dir = os.path.join(self._images_root, session_id)
        os.makedirs(session_dir, exist_ok=True)
        stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{stamp}_{uuid.uuid4().hex[:8]}.{safe_format}"
        abs_path = os.path.join(session_dir, filename)
        with open(abs_path, "wb") as handle:
            handle.write(image_bytes)
        return self._to_relative_path(abs_path)

    def abs_image_path(self, rel_path: str) -> str:
        if not rel_path:
            return ""
        if os.path.isabs(rel_path):
            return rel_path
        return os.path.join(self._root_dir, rel_path)

    def _to_relative_path(self, abs_path: str) -> str:
        try:
            return os.path.relpath(abs_path, self._root_dir)
        except ValueError:
            return abs_path
