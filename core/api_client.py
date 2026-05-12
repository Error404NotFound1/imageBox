import base64
import time
from typing import List

import requests

from core.config_store import AppConfig, normalize_image_size


class ImageApiClient:
    def __init__(self, config: AppConfig) -> None:
        self._config = config

    def generate(self, prompt: str, n: int = 1) -> List[bytes]:
        if not prompt.strip():
            raise ValueError("Prompt is empty")

        max_retries = max(1, int(self._config.max_retries or 3))

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._config.api_key}",
        }
        payload = {
            "model": self._config.model,
            "prompt": prompt,
            "n": n,
            "quality": self._config.quality,
            "format": self._config.image_format,
        }

        payload["size"] = normalize_image_size(self._config.size)

        last_error: Exception | None = None
        for attempt in range(1, max_retries + 1):
            try:
                response = requests.post(
                    self._config.api_url,
                    headers=headers,
                    json=payload,
                    timeout=self._config.timeout_sec,
                )
                if response.status_code in {429, 500, 502, 503, 504}:
                    message = self._status_message(response.status_code)
                    last_error = RuntimeError(message)
                    if attempt < max_retries:
                        time.sleep(8 * attempt)
                        continue
                    raise RuntimeError(message)
                response.raise_for_status()

                try:
                    result = response.json()
                except Exception as exc:
                    raise RuntimeError(f"Invalid JSON response: {exc}")

                error_message = self._extract_error_message(result)
                if error_message:
                    if self._is_retryable_error(error_message) and attempt < max_retries:
                        time.sleep(2 * attempt)
                        continue
                    raise RuntimeError(f"API error: {error_message}")

                images = self._extract_images(result)
                if images:
                    return images

                last_error = RuntimeError(f"No image data returned. Response keys: {list(result.keys())}")
                if attempt < max_retries:
                    time.sleep(2 * attempt)
                    continue
                raise last_error
            except Exception as exc:
                last_error = exc
                if attempt < max_retries:
                    time.sleep(8 * attempt)
                    continue
                raise RuntimeError(str(last_error))

        raise RuntimeError(str(last_error) if last_error else "Request failed")

    def _download_url(self, url: str) -> bytes:
        response = requests.get(url, timeout=self._config.timeout_sec)
        response.raise_for_status()
        return response.content

    def _extract_error_message(self, result: object) -> str:
        if not isinstance(result, dict):
            return ""
        error_info = result.get("error")
        if not error_info:
            return ""
        if isinstance(error_info, dict):
            return str(error_info.get("message") or error_info)
        return str(error_info)

    def _extract_images(self, result: object) -> List[bytes]:
        images: List[bytes] = []
        if not isinstance(result, dict):
            return images
        data_items = result.get("data", []) or []
        for item in data_items:
            if "b64_json" in item:
                images.append(base64.b64decode(item["b64_json"]))
            elif "url" in item:
                images.append(self._download_url(item["url"]))
        return images

    def _is_retryable_error(self, message: str) -> bool:
        lowered = message.lower()
        return any(
            token in lowered
            for token in [
                "overload",
                "busy",
                "rate limit",
                "too many",
                "temporar",
                "timeout",
                "负载",
                "繁忙",
                "稍后",
                "限流",
            ]
        )


    def _status_message(self, status_code: int) -> str:
        if status_code == 503:
            return "503 Server Error: Service Unavailable"
        if status_code == 429:
            return "429 Client Error: Too Many Requests"
        if status_code == 500:
            return "500 Server Error: Internal Server Error"
        if status_code == 502:
            return "502 Server Error: Bad Gateway"
        if status_code == 504:
            return "504 Server Error: Gateway Timeout"
        return f"HTTP {status_code}"
