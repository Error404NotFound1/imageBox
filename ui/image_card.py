from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QMenu, QToolTip, QVBoxLayout

from ui.image_preview import ImagePreviewDialog


class _PreviewLabel(QLabel):
    def __init__(self, on_double_click, parent=None) -> None:
        super().__init__(parent)
        self._on_double_click = on_double_click

    def mouseDoubleClickEvent(self, event) -> None:
        if self._on_double_click is not None:
            self._on_double_click()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class ImageCard(QFrame):
    def __init__(self, max_width: int = 720, parent=None) -> None:
        super().__init__(parent)
        self._max_width = max_width
        self._image = QImage()
        self._source_path = ""

        self.setCursor(Qt.PointingHandCursor)

        self._label = _PreviewLabel(self.open_preview)
        self._label.setAlignment(Qt.AlignCenter)
        self._label.setMinimumHeight(120)
        self._label.setToolTip("Double-click to open full size")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(self._label)

        self.setObjectName("imageCard")

    def set_image_from_path(self, path: str) -> None:
        self._source_path = path
        image = QImage(path)
        self._set_image(image)

    def set_image_from_bytes(self, data: bytes) -> None:
        self._source_path = ""
        image = QImage.fromData(data)
        self._set_image(image)

    def _set_image(self, image: QImage) -> None:
        self._image = image
        self._apply_pixmap()

    def _apply_pixmap(self) -> None:
        if self._image.isNull():
            return
        available = max(1, self._label.width())
        target_width = min(self._max_width, available)
        pixmap = QPixmap.fromImage(self._image)
        scaled = pixmap.scaledToWidth(target_width, Qt.SmoothTransformation)
        self._label.setPixmap(scaled)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_pixmap()

    def open_preview(self) -> None:
        if self._image.isNull():
            return
        image = QImage(self._source_path) if self._source_path else self._image
        if image.isNull():
            image = self._image
        dialog = ImagePreviewDialog(image, parent=self.window())
        dialog.exec()

    def mouseDoubleClickEvent(self, event) -> None:
        self.open_preview()
        event.accept()

    def contextMenuEvent(self, event) -> None:
        if self._image.isNull():
            return
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: #ffffff; color: #1c2233; border: 1px solid #cfd8e6; padding: 4px; }"
            "QMenu::item { padding: 6px 18px; border-radius: 6px; }"
            "QMenu::item:selected { background: #2f6fed; color: #ffffff; }"
            "QMenu::separator { height: 1px; background: #e3e8f2; margin: 4px 8px; }"
        )
        copy_action = menu.addAction("Copy Image")
        action = menu.exec(event.globalPos())
        if action == copy_action:
            self.copy_to_clipboard()
            QToolTip.showText(event.globalPos(), "Image copied")

    def copy_to_clipboard(self) -> None:
        if self._image.isNull():
            return
        QApplication.clipboard().setImage(self._image)
