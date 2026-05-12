from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget


class _ZoomScrollArea(QScrollArea):
    def __init__(self, zoom_in, zoom_out, parent=None) -> None:
        super().__init__(parent)
        self._zoom_in = zoom_in
        self._zoom_out = zoom_out

    def wheelEvent(self, event) -> None:
        if event.modifiers() & Qt.ControlModifier:
            if event.angleDelta().y() > 0:
                self._zoom_in()
            else:
                self._zoom_out()
            event.accept()
            return
        super().wheelEvent(event)


class ImagePreviewDialog(QDialog):
    _min_zoom = 0.1
    _max_zoom = 6.0
    _zoom_step = 1.25

    def __init__(self, image: QImage, parent=None) -> None:
        super().__init__(parent)
        self._image = image.copy()
        self._pixmap = QPixmap.fromImage(self._image)
        self._zoom_factor = 1.0

        self.setWindowTitle(f"Image Preview - {image.width()} x {image.height()}")
        self.setMinimumSize(960, 720)

        toolbar = QWidget()
        toolbar.setObjectName("previewToolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(8)

        zoom_out_button = QPushButton("-")
        zoom_out_button.setFixedWidth(40)
        zoom_out_button.clicked.connect(self.zoom_out)

        actual_size_button = QPushButton("100%")
        actual_size_button.clicked.connect(self.actual_size)

        fit_button = QPushButton("适应窗口")
        fit_button.clicked.connect(self.fit_to_window)

        zoom_in_button = QPushButton("+")
        zoom_in_button.setFixedWidth(40)
        zoom_in_button.clicked.connect(self.zoom_in)

        self._zoom_label = QLabel()
        self._zoom_label.setObjectName("zoomLabel")

        toolbar_layout.addWidget(zoom_out_button)
        toolbar_layout.addWidget(actual_size_button)
        toolbar_layout.addWidget(fit_button)
        toolbar_layout.addWidget(zoom_in_button)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(self._zoom_label)

        self._image_label = QLabel()
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setStyleSheet("background: #111827; padding: 8px;")
        self._image_label.setPixmap(self._pixmap)
        self._image_label.adjustSize()

        self._scroll_area = _ZoomScrollArea(self.zoom_in, self.zoom_out)
        self._scroll_area.setWidgetResizable(False)
        self._scroll_area.setAlignment(Qt.AlignCenter)
        self._scroll_area.setFrameShape(QScrollArea.NoFrame)

        self._scroll_area.setWidget(self._image_label)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.addWidget(toolbar)
        layout.addWidget(self._scroll_area)
        layout.addWidget(buttons)

        self.setStyleSheet(
            "QDialog { background: #0f172a; }"
            "QWidget#previewToolbar QPushButton { background: #1f2937; color: #f9fafb; border: 1px solid #334155; border-radius: 8px; padding: 5px 12px; }"
            "QWidget#previewToolbar QPushButton:hover { background: #334155; }"
            "QWidget#previewToolbar QPushButton:pressed { background: #111827; }"
            "QWidget#previewToolbar QLabel#zoomLabel { color: #e5e7eb; font-weight: 600; padding-right: 4px; }"
            "QDialogButtonBox QPushButton { min-width: 84px; }"
            "QDialogButtonBox QPushButton { background: #e5e7eb; color: #111827; border: 1px solid #cbd5e1; border-radius: 8px; padding: 6px 12px; }"
            "QDialogButtonBox QPushButton:hover { background: #f3f4f6; }"
        )

        self._update_zoom_label()

    def zoom_in(self) -> None:
        self._set_zoom(self._zoom_factor * self._zoom_step)

    def zoom_out(self) -> None:
        self._set_zoom(self._zoom_factor / self._zoom_step)

    def actual_size(self) -> None:
        self._set_zoom(1.0)

    def fit_to_window(self) -> None:
        if self._pixmap.isNull():
            return
        viewport = self._scroll_area.viewport().size()
        if viewport.width() <= 0 or viewport.height() <= 0:
            return
        width_scale = viewport.width() / max(1, self._pixmap.width())
        height_scale = viewport.height() / max(1, self._pixmap.height())
        self._set_zoom(min(width_scale, height_scale))

    def _set_zoom(self, zoom_factor: float) -> None:
        bounded = max(self._min_zoom, min(self._max_zoom, zoom_factor))
        self._zoom_factor = bounded
        if self._pixmap.isNull():
            return
        target_width = max(1, int(self._pixmap.width() * self._zoom_factor))
        target_height = max(1, int(self._pixmap.height() * self._zoom_factor))
        scaled = self._pixmap.scaled(target_width, target_height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._image_label.setPixmap(scaled)
        self._image_label.adjustSize()
        self._update_zoom_label()

    def _update_zoom_label(self) -> None:
        self._zoom_label.setText(f"{round(self._zoom_factor * 100)}%")
