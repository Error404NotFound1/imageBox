from PySide6.QtCore import QObject, QRunnable, Signal

from core.api_client import ImageApiClient
from core.config_store import AppConfig


class ImageGenerationSignals(QObject):
    finished = Signal(str, str, object)
    error = Signal(str, str, str)


class ImageGenerationTask(QRunnable):
    def __init__(self, session_id: str, status_message_id: str, prompt: str, config: AppConfig) -> None:
        super().__init__()
        self._session_id = session_id
        self._status_message_id = status_message_id
        self._prompt = prompt
        self._config = config
        self.signals = ImageGenerationSignals()

    def run(self) -> None:
        client = ImageApiClient(self._config)
        try:
            images = client.generate(self._prompt)
            self.signals.finished.emit(self._session_id, self._status_message_id, images)
        except Exception as exc:
            self.signals.error.emit(self._session_id, self._status_message_id, str(exc))
