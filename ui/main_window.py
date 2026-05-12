from collections import deque
import time

from PySide6.QtCore import Qt, QThreadPool, QTimer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.config_store import ConfigStore
from core.models import Message, Session
from core.session_store import SessionStore
from core.tasks import ImageGenerationTask
from ui.composer import ComposerEdit
from ui.chat_view import ChatView
from ui.settings_dialog import SettingsDialog


class MainWindow(QMainWindow):
    def __init__(self, config_store: ConfigStore, session_store: SessionStore) -> None:
        super().__init__()
        self.setWindowTitle("ImageBox")

        self._config_store = config_store
        self._session_store = session_store
        self._config = self._config_store.load()

        self._sessions = self._session_store.load_sessions()
        if not self._sessions:
            self._sessions = [Session.create("Session 1")]

        self._busy_counts = {session.session_id: 0 for session in self._sessions}

        self._thread_pool = QThreadPool.globalInstance()
        self._thread_pool.setMaxThreadCount(4)

        self._pending_queue = deque()
        self._request_map: dict[str, dict] = {}
        self._active_status_ids: set[str] = set()
        self._requeue_counts: dict[str, int] = {}
        self._cooldown_sec = 3.0
        self._max_concurrent = 1
        self._last_start_ts = 0.0
        self._pump_scheduled = False

        self._build_ui()
        self._refresh_session_list()
        self._select_session(self._sessions[0].session_id)
        self._update_send_enabled()

    def closeEvent(self, event) -> None:
        self._session_store.save_sessions(self._sessions)
        super().closeEvent(event)

    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(1)

        left_panel = QWidget()
        left_panel.setObjectName("leftPanel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(12, 12, 12, 12)

        header = QHBoxLayout()
        header_label = QLabel("Sessions")
        header_label.setObjectName("sectionTitle")
        self._new_button = QPushButton("New")
        self._new_button.setObjectName("ghostButton")
        self._new_button.clicked.connect(self._on_new_session)
        header.addWidget(header_label)
        header.addStretch()
        header.addWidget(self._new_button)

        self._session_list = QListWidget()
        self._session_list.setObjectName("sessionList")
        self._session_list.setSpacing(4)
        self._session_list.currentItemChanged.connect(self._on_session_changed)

        actions = QHBoxLayout()
        self._rename_button = QPushButton("Rename")
        self._delete_button = QPushButton("Delete")
        self._rename_button.clicked.connect(self._on_rename_session)
        self._delete_button.clicked.connect(self._on_delete_session)
        actions.addWidget(self._rename_button)
        actions.addWidget(self._delete_button)

        self._settings_button = QPushButton("Settings")
        self._settings_button.setObjectName("ghostButton")
        self._settings_button.clicked.connect(self._open_settings)

        left_layout.addLayout(header)
        left_layout.addWidget(self._session_list)
        left_layout.addLayout(actions)
        left_layout.addStretch()
        left_layout.addWidget(self._settings_button)

        right_panel = QWidget()
        right_panel.setObjectName("rightPanel")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(12, 12, 12, 12)

        self._chat_view = ChatView()
        self._chat_view.setObjectName("chatView")

        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self._input_edit = ComposerEdit()
        self._input_edit.setPlaceholderText("Type a prompt and press Send")
        self._input_edit.textChanged.connect(self._update_send_enabled)
        self._input_edit.sendRequested.connect(self._on_send)
        self._input_edit.heightChanged.connect(self._on_composer_height_changed)

        self._send_button = QPushButton("Send")
        self._send_button.setObjectName("primaryButton")
        self._send_button.setMinimumHeight(40)
        self._send_button.clicked.connect(self._on_send)

        input_row.addWidget(self._input_edit, 1)
        input_row.addWidget(self._send_button, 0, Qt.AlignBottom)

        right_layout.addWidget(self._chat_view)
        right_layout.addLayout(input_row)

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(1, 1)

        root_layout.addWidget(splitter)
        self.setCentralWidget(root)

        self._apply_styles()
        self.statusBar().showMessage("Ready")

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            "QMainWindow { background: #eef1f7; }"
            "QWidget { font-family: 'Avenir Next', 'Avenir', 'Helvetica'; font-size: 13px; color: #1c2233; }"
            "#leftPanel { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f3f5fc, stop:1 #e9edf8); }"
            "#rightPanel { background: #f9fbff; }"
            "#sectionTitle { font-weight: 600; font-size: 14px; color: #2a3554; }"
            "#chatView { background: #f7f9ff; border: 1px solid #e2e7f2; border-radius: 14px; }"
            "QSplitter::handle { background: #e1e5f0; }"
            "QScrollArea { border: none; background: transparent; }"
            "QScrollBar:vertical { width: 8px; background: transparent; margin: 4px 2px; }"
            "QScrollBar::handle:vertical { background: #c7ccdb; border-radius: 4px; min-height: 24px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
            "QListWidget#sessionList { background: #f7f8fc; border: 1px solid #dde1ed; border-radius: 12px; padding: 6px; }"
            "QListWidget::item { padding: 8px 10px; margin: 2px 4px; border-radius: 8px; }"
            "QListWidget::item:hover { background: #e7ecfb; }"
            "QListWidget::item:selected { background: #2f6fed; color: white; }"
            "QLineEdit { padding: 8px 10px; border: 1px solid #d1d6e4; border-radius: 10px; background: white; }"
            "QTextEdit#promptComposer { padding: 10px 12px; border: 1px solid #d1d6e4; border-radius: 12px; background: white; }"
            "QTextEdit#promptComposer QScrollBar:vertical { width: 8px; background: transparent; margin: 4px 2px; }"
            "QTextEdit#promptComposer QScrollBar::handle:vertical { background: #c7ccdb; border-radius: 4px; min-height: 18px; }"
            "QTextEdit#promptComposer QScrollBar::add-line:vertical, QTextEdit#promptComposer QScrollBar::sub-line:vertical { height: 0px; }"
            "QComboBox { padding: 7px 32px 7px 10px; border: 1px solid #d1d6e4; border-radius: 10px; background: white; }"
            "QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 26px; border-left: 1px solid #d1d6e4; border-top-right-radius: 10px; border-bottom-right-radius: 10px; background: #f5f7fd; }"
            "QComboBox::down-arrow { width: 10px; height: 10px; }"
            "QComboBox:editable { background: white; }"
            "QComboBox QLineEdit { border: none; background: transparent; padding: 0; }"
            "QComboBox QAbstractItemView { background: white; border: 1px solid #d9dfe9; selection-background-color: #2f6fed; selection-color: white; }"
            "QGroupBox { border: 1px solid #e0e6f2; border-radius: 12px; margin-top: 10px; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #2a3554; font-weight: 600; }"
            "QLabel#dialogTitle { font-size: 16px; font-weight: 600; color: #1f2a44; }"
            "QLabel#dialogSubtitle { color: #6b748a; margin-bottom: 6px; }"
            "QCheckBox { spacing: 8px; }"
            "QPushButton { padding: 6px 12px; border-radius: 8px; background: #e4e9f7; color: #24345e; border: 1px solid #d0d6e6; }"
            "QPushButton:hover { background: #dbe2f4; }"
            "QPushButton:pressed { background: #cfd7ef; }"
            "QPushButton:disabled { background: #e9edf7; color: #9aa6c0; }"
            "QPushButton#primaryButton { background: #2f6fed; color: white; border: none; padding: 8px 14px; }"
            "QPushButton#primaryButton:hover { background: #295fde; }"
            "QPushButton#ghostButton { background: transparent; border: 1px solid #cdd3e2; color: #26304a; }"
            "QPushButton#copyButton { background: rgba(255, 255, 255, 0.92); border: 1px solid #cfd8e6; color: #344054; padding: 1px 10px; font-size: 12px; border-radius: 11px; }"
            "QPushButton#copyButton:hover { background: #ffffff; border-color: #2f6fed; color: #2f6fed; }"
            "QPushButton#copyButton:pressed { background: #eef4ff; border-color: #1f4fb8; color: #1f4fb8; }"
            "QDialog { background: #f9fbff; }"
            "QDialogButtonBox QPushButton { min-width: 84px; }"
            "QStatusBar { background: #eef1f7; color: #657089; }"
            "QToolTip { background: #1c2233; color: #f2f5ff; border: 1px solid #2b3754; padding: 4px 6px; }"
            "#userBubble { background: #2f6fed; color: white; border-radius: 12px; }"
            "#systemBubble { background: #eef2f8; color: #1d2333; border-radius: 12px; }"
            "#statusBubble { background: #fff1d0; color: #4d3a00; border-radius: 12px; }"
            "#errorBubble { background: #ffe1e1; color: #7a1010; border-radius: 12px; }"
            "#imageCard { border: 1px solid #e2e6f0; border-radius: 12px; background: #ffffff; }"
        )

    def _refresh_session_list(self, selected_id: str | None = None) -> None:
        if selected_id is None:
            current = self._session_list.currentItem()
            selected_id = current.data(Qt.UserRole) if current else None

        self._session_list.clear()
        for session in self._sessions:
            busy = self._busy_counts.get(session.session_id, 0) > 0
            title = f"{session.title} - Generating" if busy else session.title
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, session.session_id)
            self._session_list.addItem(item)

        if selected_id:
            self._select_session(selected_id)
        elif self._sessions:
            self._select_session(self._sessions[0].session_id)

    def _select_session(self, session_id: str) -> None:
        for i in range(self._session_list.count()):
            item = self._session_list.item(i)
            if item.data(Qt.UserRole) == session_id:
                self._session_list.setCurrentItem(item)
                return

    def _current_session(self) -> Session | None:
        item = self._session_list.currentItem()
        if not item:
            return None
        session_id = item.data(Qt.UserRole)
        return self._find_session(session_id)

    def _find_session(self, session_id: str) -> Session | None:
        for session in self._sessions:
            if session.session_id == session_id:
                return session
        return None

    def _on_session_changed(self, current: QListWidgetItem, _) -> None:
        if not current:
            return
        session_id = current.data(Qt.UserRole)
        session = self._find_session(session_id)
        if session:
            self._render_session(session, animate_last=False)
        self._update_send_enabled()

    def _render_session(self, session: Session, animate_last: bool) -> None:
        self._chat_view.set_messages(session.messages, self._resolve_image_path, animate_last=animate_last)

    def _resolve_image_path(self, rel_path: str) -> str:
        return self._session_store.abs_image_path(rel_path)

    def _on_new_session(self) -> None:
        title = f"Session {len(self._sessions) + 1}"
        session = Session.create(title)
        self._sessions.append(session)
        self._busy_counts[session.session_id] = 0
        self._refresh_session_list(selected_id=session.session_id)
        self._session_store.save_sessions(self._sessions)

    def _on_rename_session(self) -> None:
        session = self._current_session()
        if not session:
            return
        new_name, ok = QInputDialog.getText(self, "Rename Session", "New name", text=session.title)
        if ok and new_name.strip():
            session.title = new_name.strip()
            session.touch()
            self._refresh_session_list(selected_id=session.session_id)
            self._session_store.save_sessions(self._sessions)

    def _on_delete_session(self) -> None:
        session = self._current_session()
        if not session:
            return
        if self._busy_counts.get(session.session_id, 0) > 0:
            QMessageBox.warning(self, "Busy", "This session is generating. Please wait.")
            return
        confirm = QMessageBox.question(self, "Delete Session", "Delete this session and its history?")
        if confirm != QMessageBox.Yes:
            return
        self._sessions = [s for s in self._sessions if s.session_id != session.session_id]
        self._busy_counts.pop(session.session_id, None)
        if not self._sessions:
            self._sessions = [Session.create("Session 1")]
        self._refresh_session_list(selected_id=self._sessions[0].session_id)
        self._session_store.save_sessions(self._sessions)

    def _open_settings(self) -> None:
        dialog = SettingsDialog(self._config, self)
        if dialog.exec() == QDialog.Accepted:
            self._config = dialog.get_config()
            self._config_store.save(self._config)
            self._update_send_enabled()
            self.statusBar().showMessage("Settings saved", 3000)
            self._max_concurrent = 1
            self._cooldown_sec = 3.0

    def _update_send_enabled(self) -> None:
        has_prompt = bool(self._input_edit.toPlainText().strip())
        ready = self._config.is_ready()
        self._send_button.setEnabled(has_prompt and ready)

    def _on_send(self) -> None:
        prompt = self._input_edit.toPlainText().strip()
        if not prompt:
            return
        if not self._config.is_ready():
            self.statusBar().showMessage("Set API URL and key in Settings", 4000)
            return
        session = self._current_session()
        if not session:
            return

        user_message = Message.user(prompt)
        status_message = Message.status("Queued...")
        session.messages.extend([user_message, status_message])
        session.touch()
        self._input_edit.clear()
        self._render_session(session, animate_last=True)

        self._session_store.save_sessions(self._sessions)
        self._increment_busy(session.session_id)
        self._enqueue_request(session.session_id, status_message.message_id, prompt)

    def _on_composer_height_changed(self, _: int) -> None:
        QTimer.singleShot(0, self._chat_view.scroll_to_bottom)

    def _on_task_finished(self, session_id: str, status_message_id: str, images: object) -> None:
        session = self._find_session(session_id)
        if not session:
            return
        self._active_status_ids.discard(status_message_id)
        self._remove_message(session, status_message_id)

        added = False
        for image_bytes in images:
            rel_path = self._session_store.save_image(session_id, image_bytes, self._config.image_format)
            session.messages.append(Message.image(rel_path))
            added = True

        if not added:
            session.messages.append(Message.error("No images returned"))

        session.touch()
        self._decrement_busy(session.session_id)
        self._render_session(session, animate_last=True)
        self._session_store.save_sessions(self._sessions)
        self._requeue_counts.pop(status_message_id, None)
        self._request_map.pop(status_message_id, None)
        self._pump_queue()

    def _on_task_error(self, session_id: str, status_message_id: str, error_text: str) -> None:
        session = self._find_session(session_id)
        if not session:
            return
        self._active_status_ids.discard(status_message_id)

        if self._is_retryable_error(error_text):
            attempt = self._requeue_counts.get(status_message_id, 0)
            delay = self._retry_delay(attempt)
            if delay is not None:
                self._requeue_counts[status_message_id] = attempt + 1
                self._update_message_text(session, status_message_id, f"Rate limited. Retrying in {delay}s...")
                QTimer.singleShot(
                    int(delay * 1000),
                    lambda: self._enqueue_request(
                        session_id,
                        status_message_id,
                        self._request_map.get(status_message_id, {}).get("prompt", ""),
                        is_retry=True,
                    ),
                )
                return

        self._remove_message(session, status_message_id)
        session.messages.append(Message.error(error_text))
        session.touch()
        self._decrement_busy(session.session_id)
        self._render_session(session, animate_last=True)
        self._session_store.save_sessions(self._sessions)
        self._requeue_counts.pop(status_message_id, None)
        self._request_map.pop(status_message_id, None)
        self._pump_queue()

    def _remove_message(self, session: Session, message_id: str) -> None:
        session.messages = [m for m in session.messages if m.message_id != message_id]

    def _increment_busy(self, session_id: str) -> None:
        self._busy_counts[session_id] = self._busy_counts.get(session_id, 0) + 1
        self._refresh_session_list(selected_id=session_id)

    def _decrement_busy(self, session_id: str) -> None:
        if session_id in self._busy_counts:
            self._busy_counts[session_id] = max(0, self._busy_counts[session_id] - 1)
        self._refresh_session_list(selected_id=session_id)

    def _enqueue_request(self, session_id: str, status_message_id: str, prompt: str, is_retry: bool = False) -> None:
        if not prompt:
            return
        self._request_map[status_message_id] = {"session_id": session_id, "prompt": prompt}
        if not is_retry:
            self._update_message_text(self._find_session(session_id), status_message_id, "Queued...")
        self._pending_queue.append(status_message_id)
        self._schedule_pump()

    def _schedule_pump(self) -> None:
        if self._pump_scheduled:
            return
        self._pump_scheduled = True
        QTimer.singleShot(0, self._pump_queue)

    def _pump_queue(self) -> None:
        self._pump_scheduled = False
        if not self._pending_queue:
            return
        if len(self._active_status_ids) >= self._max_concurrent:
            return
        now = time.monotonic()
        cooldown_left = self._cooldown_sec - (now - self._last_start_ts)
        if cooldown_left > 0:
            self._pump_scheduled = True
            QTimer.singleShot(int(cooldown_left * 1000), self._pump_queue)
            return

        status_message_id = self._pending_queue.popleft()
        if status_message_id in self._active_status_ids:
            self._schedule_pump()
            return
        payload = self._request_map.get(status_message_id)
        if not payload:
            self._schedule_pump()
            return
        session_id = payload.get("session_id")
        prompt = payload.get("prompt", "")
        session = self._find_session(session_id)
        if not session:
            self._schedule_pump()
            return

        self._active_status_ids.add(status_message_id)
        self._update_message_text(session, status_message_id, "Generating image...")
        task = ImageGenerationTask(session_id, status_message_id, prompt, self._config)
        task.signals.finished.connect(self._on_task_finished)
        task.signals.error.connect(self._on_task_error)
        self._thread_pool.start(task)
        self._last_start_ts = time.monotonic()
        self._schedule_pump()

    def _update_message_text(self, session: Session | None, message_id: str, text: str) -> None:
        if not session:
            return
        updated = False
        for message in session.messages:
            if message.message_id == message_id:
                message.text = text
                updated = True
                break
        if not updated:
            return
        session.touch()
        current = self._current_session()
        if current and current.session_id == session.session_id:
            self._render_session(session, animate_last=False)
        self._session_store.save_sessions(self._sessions)

    def _retry_delay(self, attempt: int) -> float | None:
        delays = [5.0, 10.0, 20.0]
        if attempt >= len(delays):
            return None
        return delays[attempt]

    def _is_retryable_error(self, error_text: str) -> bool:
        lowered = error_text.lower()
        return any(
            token in lowered
            for token in [
                "overload",
                "busy",
                "rate limit",
                "too many",
                "temporar",
                "timeout",
                "429",
                "503",
                "500",
                "502",
                "504",
                "负载",
                "繁忙",
                "稍后",
                "限流",
            ]
        )
