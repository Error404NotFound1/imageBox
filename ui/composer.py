from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QTextOption
from PySide6.QtWidgets import QTextEdit


class ComposerEdit(QTextEdit):
    sendRequested = Signal()
    heightChanged = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._min_height = 44
        self._max_height = 160
        self._current_height = self._min_height

        self.setObjectName("promptComposer")
        self.setAcceptRichText(False)
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTabChangesFocus(True)

        self.textChanged.connect(self._update_height)
        self.cursorPositionChanged.connect(self._ensure_cursor_visible)
        self._update_height()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if event.modifiers() & Qt.ShiftModifier:
                super().keyPressEvent(event)
                self._ensure_cursor_visible()
                return
            event.accept()
            self.sendRequested.emit()
            return
        super().keyPressEvent(event)
        self._ensure_cursor_visible()

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        if event.buttons() & Qt.LeftButton:
            self._ensure_cursor_visible()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_height()

    def _ensure_cursor_visible(self) -> None:
        self.ensureCursorVisible()

    def _update_height(self) -> None:
        document_height = self.document().documentLayout().documentSize().height()
        frame_height = self.frameWidth() * 2
        margin_height = self.contentsMargins().top() + self.contentsMargins().bottom()
        new_height = int(document_height + frame_height + margin_height + 10)
        new_height = max(self._min_height, min(self._max_height, new_height))

        if new_height != self._current_height:
            self._current_height = new_height
            self.setFixedHeight(new_height)
            self.heightChanged.emit(new_height)

        self._ensure_cursor_visible()