from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from core.config_store import AppConfig, SUPPORTED_IMAGE_SIZES


class SettingsDialog(QDialog):
    def __init__(self, config: AppConfig, parent=None) -> None:
        super().__init__(parent)
        self._config = config
        self.setWindowTitle("Settings")
        self.setMinimumWidth(520)

        title = QLabel("Settings")
        title.setObjectName("dialogTitle")
        subtitle = QLabel("Configure API and generation options")
        subtitle.setObjectName("dialogSubtitle")

        self._url_edit = QLineEdit(config.api_url)
        self._url_edit.setPlaceholderText("https://example.com/v1/images/generations")
        self._url_edit.setMinimumWidth(320)
        self._key_edit = QLineEdit(config.api_key)
        self._key_edit.setEchoMode(QLineEdit.Password)
        self._key_edit.setPlaceholderText("sk-...")
        self._model_edit = self._build_combo(
            ["gpt-image-2", "gpt-image-1.5"],
            config.model,
        )
        self._size_edit = self._build_combo(
            list(SUPPORTED_IMAGE_SIZES),
            config.size,
        )
        self._quality_edit = self._build_combo(
            ["low", "medium", "high"],
            config.quality,
        )
        self._format_edit = self._build_combo(
            ["png", "jpeg", "webp"],
            config.image_format,
        )

        self._show_key = QCheckBox("Show key")
        self._show_key.stateChanged.connect(self._toggle_key_visibility)

        api_group = QGroupBox("Connection")
        api_form = QFormLayout(api_group)
        api_form.setLabelAlignment(Qt.AlignLeft)
        api_form.setFormAlignment(Qt.AlignTop)
        api_form.addRow("API URL", self._url_edit)
        api_form.addRow("API Key", self._key_edit)
        api_form.addRow("", self._show_key)

        gen_group = QGroupBox("Generation")
        gen_form = QFormLayout(gen_group)
        gen_form.setLabelAlignment(Qt.AlignLeft)
        gen_form.setFormAlignment(Qt.AlignTop)
        gen_form.addRow("Model", self._model_edit)
        gen_form.addRow("Size", self._size_edit)
        gen_form.addRow("Quality", self._quality_edit)
        gen_form.addRow("Format", self._format_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(api_group)
        layout.addWidget(gen_group)
        layout.addWidget(buttons)

        self._apply_styles()

    def _toggle_key_visibility(self, state: int) -> None:
        self._key_edit.setEchoMode(QLineEdit.Normal if state else QLineEdit.Password)

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            "QDialog { background: #f5f7fb; }"
            "QLabel { color: #1c2233; }"
            "QLabel#dialogTitle { font-size: 16px; font-weight: 600; color: #1f2a44; }"
            "QLabel#dialogSubtitle { color: #6b748a; margin-bottom: 6px; }"
            "QGroupBox { background: rgba(255, 255, 255, 0.92); border: 1px solid #e0e6f2; border-radius: 12px; margin-top: 10px; padding-top: 8px; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #2a3554; font-weight: 600; }"
            "QLineEdit, QComboBox { background: white; color: #1c2233; border: 1px solid #d1d6e4; border-radius: 10px; }"
            "QLineEdit { padding: 8px 10px; }"
            "QComboBox { padding: 7px 32px 7px 10px; }"
            "QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 26px; border-left: 1px solid #d1d6e4; border-top-right-radius: 10px; border-bottom-right-radius: 10px; background: #f5f7fd; }"
            "QComboBox QAbstractItemView { background: white; color: #1c2233; border: 1px solid #d9dfe9; selection-background-color: #2f6fed; selection-color: white; }"
            "QCheckBox { color: #1c2233; spacing: 8px; }"
            "QDialogButtonBox QPushButton { min-width: 84px; }"
        )

    def _build_combo(self, options: list[str], current: str) -> QComboBox:
        combo = QComboBox()
        combo.setEditable(False)
        combo.addItems(options)
        if current in options:
            combo.setCurrentText(current)
        else:
            combo.setCurrentIndex(0)
        return combo

    def get_config(self) -> AppConfig:
        return AppConfig(
            api_url=self._url_edit.text().strip(),
            api_key=self._key_edit.text().strip(),
            model=self._model_edit.currentText().strip(),
            size=self._size_edit.currentText().strip(),
            quality=self._quality_edit.currentText().strip(),
            image_format=self._format_edit.currentText().strip(),
            timeout_sec=self._config.timeout_sec,
            max_retries=self._config.max_retries,
        )
