from PySide6.QtCore import QPropertyAnimation, QTimer, Qt
from PySide6.QtWidgets import QApplication, QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from core.models import Message, MessageType
from ui.image_card import ImageCard


class ChatView(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._bubble_min_width = 180
        self._bubble_max_ratio = 0.58
        self._bubble_max_ratio_user = 0.92

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self._content = QWidget()
        self._layout = QVBoxLayout(self._content)
        self._layout.setContentsMargins(16, 16, 16, 16)
        self._layout.setSpacing(12)
        self._layout.addStretch()

        self._scroll.setWidget(self._content)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._scroll)

    def set_messages(self, messages: list[Message], resolve_image_path, animate_last: bool = False) -> None:
        self._clear_messages()
        for message in messages:
            self._add_message_widget(message, resolve_image_path, animate=False)
        self._layout.addStretch()
        self._content.adjustSize()
        self._content.updateGeometry()
        if animate_last and messages:
            self._animate_last_widget()
        self._scroll_to_bottom()

    def add_message(self, message: Message, resolve_image_path, animate: bool = True) -> None:
        self._remove_stretch()
        self._add_message_widget(message, resolve_image_path, animate=animate)
        self._layout.addStretch()
        self._content.adjustSize()
        self._content.updateGeometry()
        self._scroll_to_bottom()

    def _clear_messages(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _remove_stretch(self) -> None:
        if self._layout.count() == 0:
            return
        item = self._layout.itemAt(self._layout.count() - 1)
        if item.spacerItem() is not None:
            self._layout.takeAt(self._layout.count() - 1)

    def _add_message_widget(self, message: Message, resolve_image_path, animate: bool) -> None:
        if message.message_type == MessageType.IMAGE:
            widget = self._build_image_message(resolve_image_path(message.image_path))
            self._layout.addWidget(widget)
        else:
            widget = self._build_text_message(message)
            self._layout.addWidget(widget)
        if animate:
            self._animate_widget(widget)

    def _build_text_message(self, message: Message) -> QWidget:
        is_user = message.message_type == MessageType.USER
        is_error = message.message_type == MessageType.ERROR
        is_status = message.message_type == MessageType.STATUS

        bubble = QFrame()
        bubble.setObjectName("userBubble" if is_user else "systemBubble")
        if is_error:
            bubble.setObjectName("errorBubble")
        if is_status:
            bubble.setObjectName("statusBubble")

        label = QLabel(message.text)
        label.setObjectName("bubbleText")
        label.setWordWrap(True)
        ratio = self._bubble_max_ratio_user if is_user else self._bubble_max_ratio
        label.setProperty("bubbleRatio", ratio)
        label.setMaximumWidth(self._bubble_width_limit(ratio))
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        if is_user:
            label.setStyleSheet("color: white;")
        elif is_error:
            label.setStyleSheet("color: #7a1010;")
        elif is_status:
            label.setStyleSheet("color: #4d3a00;")
        else:
            label.setStyleSheet("color: #1d2333;")

        inner = QVBoxLayout(bubble)
        inner.setContentsMargins(12, 8, 12, 8)
        inner.addWidget(label)

        copy_text = message.text
        return self._build_message_stack(bubble, is_user, lambda: self._copy_text_to_clipboard(copy_text))

    def _build_image_message(self, image_path: str) -> QWidget:
        card = ImageCard()
        card.set_image_from_path(image_path)
        return self._build_message_stack(card, False, card.copy_to_clipboard)

    def _build_message_stack(self, content_widget: QWidget, align_right: bool, copy_callback) -> QWidget:
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(6)

        content_row = QWidget()
        content_row_layout = QHBoxLayout(content_row)
        content_row_layout.setContentsMargins(0, 0, 0, 0)
        content_row_layout.setSpacing(6)
        if align_right:
            content_row_layout.addStretch()
            content_row_layout.addWidget(content_widget)
        else:
            content_row_layout.addWidget(content_widget)
            content_row_layout.addStretch()

        action_row = QWidget()
        action_row_layout = QHBoxLayout(action_row)
        action_row_layout.setContentsMargins(0, 0, 0, 0)
        action_row_layout.setSpacing(6)

        copy_button = QPushButton("复制")
        copy_button.setObjectName("copyButton")
        copy_button.setCursor(Qt.PointingHandCursor)
        copy_button.setFixedHeight(22)
        copy_button.clicked.connect(copy_callback)

        if align_right:
            action_row_layout.addStretch()
            action_row_layout.addWidget(copy_button)
        else:
            action_row_layout.addWidget(copy_button)
            action_row_layout.addStretch()

        container_layout.addWidget(content_row)
        container_layout.addWidget(action_row)
        return container

    def _copy_text_to_clipboard(self, text: str) -> None:
        QApplication.clipboard().setText(text)

    def _scroll_to_bottom(self) -> None:
        scrollbar = self._scroll.verticalScrollBar()

        def scroll_now() -> None:
            scrollbar.setValue(scrollbar.maximum())

        QTimer.singleShot(0, scroll_now)
        QTimer.singleShot(50, scroll_now)

    def scroll_to_bottom(self) -> None:
        self._scroll.verticalScrollBar().setValue(self._scroll.verticalScrollBar().maximum())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        for label in self.findChildren(QLabel, "bubbleText"):
            ratio = label.property("bubbleRatio")
            if not isinstance(ratio, (int, float)):
                ratio = self._bubble_max_ratio
            label.setMaximumWidth(self._bubble_width_limit(float(ratio)))

    def _bubble_width_limit(self, ratio: float | None = None) -> int:
        viewport = self._scroll.viewport().width()
        if viewport <= 0:
            viewport = self.width()
        resolved_ratio = self._bubble_max_ratio if ratio is None else ratio
        return max(self._bubble_min_width, int(viewport * resolved_ratio))

    def _animate_widget(self, widget: QWidget) -> None:
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        effect.setOpacity(0.0)

        animator = QPropertyAnimation(effect, b"opacity", widget)
        animator.setDuration(180)
        animator.setStartValue(0.0)
        animator.setEndValue(1.0)
        animator.start()
        widget._fade_anim = animator

    def _animate_last_widget(self) -> None:
        if self._layout.count() < 2:
            return
        item = self._layout.itemAt(self._layout.count() - 2)
        widget = item.widget() if item else None
        if widget is not None:
            self._animate_widget(widget)
