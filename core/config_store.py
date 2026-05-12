from dataclasses import dataclass, asdict
import json
import os

from PySide6.QtCore import QStandardPaths


SUPPORTED_IMAGE_SIZES = (
    "auto",
    "1024x1024",
    "1536x1024",
    "1024x1536",
    "2048x2048",
    "2048x1152",
    "3840x2160",
    "2160x3840",
)


def normalize_image_size(size: str) -> str:
    normalized = (size or "").strip()
    return normalized if normalized in SUPPORTED_IMAGE_SIZES else "auto"


@dataclass
class AppConfig:
    api_url: str = "https://yunwu.ai/v1/images/generations"
    api_key: str = ""
    model: str = "gpt-image-2"
    size: str = "auto"
    quality: str = "medium"
    image_format: str = "png"
    timeout_sec: int = 300
    max_retries: int = 3

    def is_ready(self) -> bool:
        return bool(self.api_url.strip()) and bool(self.api_key.strip())


class ConfigStore:
    def __init__(self) -> None:
        self._root_dir = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        self._path = os.path.join(self._root_dir, "config.json")
        os.makedirs(self._root_dir, exist_ok=True)

    def load(self) -> AppConfig:
        if not os.path.exists(self._path):
            return AppConfig()
        try:
            with open(self._path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            return AppConfig()

        return AppConfig(
            api_url=data.get("api_url", AppConfig.api_url),
            api_key=data.get("api_key", AppConfig.api_key),
            model=data.get("model", AppConfig.model),
            size=normalize_image_size(data.get("size", AppConfig.size)),
            quality=data.get("quality", AppConfig.quality),
            image_format=data.get("image_format", AppConfig.image_format),
            timeout_sec=int(data.get("timeout_sec", AppConfig.timeout_sec)),
            max_retries=int(data.get("max_retries", AppConfig.max_retries)),
        )

    def save(self, config: AppConfig) -> None:
        os.makedirs(self._root_dir, exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as handle:
            json.dump(asdict(config), handle, indent=2)
