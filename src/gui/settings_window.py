import json
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QLineEdit, QMainWindow, QPushButton, QScrollArea, QSpinBox,
    QVBoxLayout, QWidget, QLabel
)

from src.core.i18n import g_i18n, _load_i18n
from src.core.settings import g_settings, _LOG_LEVELS, _LANGUAGES, \
    _UI_COLOR_THEMES, _converter, SETTINGS_FILE


class SettingsWindow(QWidget):

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 15, 30, 15)
        main_layout.setSpacing(10)

        # --- scroll area ---
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(10)

        # --- group 1 ---
        group_1 = QGroupBox()
        font = group_1.font()
        font.setPointSize(font.pointSize() + 1)
        group_1.setFont(font)
        group_1_layout = QFormLayout(group_1)
        group_1_layout.setSpacing(10)

        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["English", "简体中文", "日本語", "한국어",
                                  "Español", "Français", "Deutsch", "Italiano",
                                  "Português", "Русский"])
        self.lang_combo.setCurrentIndex(_LANGUAGES.index(g_settings.language))
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        group_1_layout.addRow(self._ui_message.SET_20260131_090301, self.lang_combo)

        content_layout.addWidget(group_1)

        # --- group 2 ---
        group_2 = QGroupBox()
        group_2_layout = QFormLayout(group_2)
        group_2_layout.setSpacing(10)

        self.metadata_dir_widget = self._create_path_picker(g_settings.metadata_directory, is_dir=True)
        group_2_layout.addRow(self._ui_message.SET_20260131_090303, self.metadata_dir_widget)

        self.resource_dir_widget = self._create_path_picker(g_settings.resource_directory, is_dir=True)
        group_2_layout.addRow(self._ui_message.SET_20260131_090304, self.resource_dir_widget)

        content_layout.addWidget(group_2)

        # --- group 3 ---
        group_3 = QGroupBox()
        font = group_3.font()
        font.setPointSize(font.pointSize() - 1)
        group_3.setFont(font)
        group_3_layout = QFormLayout(group_3)
        group_3_layout.setSpacing(10)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["☀️", "🌙"])
        self.theme_combo.setCurrentIndex(_UI_COLOR_THEMES.index(g_settings.ui_color_theme))
        group_3_layout.addRow(self._ui_message.SET_20260131_090306, self.theme_combo)

        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(6, 15)
        self.font_size_spin.setValue(g_settings.ui_font_size)
        group_3_layout.addRow(self._ui_message.SET_20260131_090307, self.font_size_spin)

        self.font_family_edit = QLineEdit(g_settings.ui_font_family)
        group_3_layout.addRow(self._ui_message.SET_20260131_090308, self.font_family_edit)

        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["█████ 10", "▓▓▓▓▓ 20", "░░░░░ 30"])
        self.log_level_combo.setCurrentIndex(_LOG_LEVELS.index(g_settings.log_level))
        group_3_layout.addRow(self._ui_message.SET_20261007_081300, self.log_level_combo)

        self.cov_sources_edit = QLineEdit(g_settings.cov_sources)
        group_3_layout.addRow(self._ui_message.SET_20260131_090310, self.cov_sources_edit)

        self.cov_country_edit = QLineEdit(g_settings.cov_country)
        group_3_layout.addRow(self._ui_message.SET_20260817_093201, self.cov_country_edit)

        self.lastfm_key_edit = QLineEdit(g_settings.lastfm_api_key)
        group_3_layout.addRow(self._ui_message.SET_20260817_093209, self.lastfm_key_edit)

        self.ffmpeg_widget = self._create_path_picker(g_settings.ffmpeg_bin_path)
        group_3_layout.addRow(self._ui_message.SET_20260817_093202, self.ffmpeg_widget)

        self.ffprobe_widget = self._create_path_picker(g_settings.ffprobe_bin_path)
        group_3_layout.addRow(self._ui_message.SET_20260817_093203, self.ffprobe_widget)

        self.pngquant_widget = self._create_path_picker(g_settings.pngquant_bin_path)
        group_3_layout.addRow(self._ui_message.SET_20260817_093204, self.pngquant_widget)

        self.libarchive_widget = self._create_path_picker(g_settings.libarchive_bin_path)
        group_3_layout.addRow(self._ui_message.SET_20260817_093207, self.libarchive_widget)

        self.winrar_widget = self._create_path_picker(g_settings.winrar_bin_path)
        group_3_layout.addRow(self._ui_message.SET_20260817_093205, self.winrar_widget)

        self.pgsql_widget = self._create_path_picker(g_settings.pgsql_bin_path, is_dir=True)
        group_3_layout.addRow(self._ui_message.SET_20260817_093206, self.pgsql_widget)

        content_layout.addWidget(group_3)
        content_layout.addStretch()

        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)

        # --- save button ---
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        restart_hint = QLabel(self._ui_message.SET_20260101_119962)
        restart_hint.setStyleSheet("color: gray;")
        btn_layout.addWidget(restart_hint)

        save_btn = QPushButton("OK")
        save_btn.setFixedWidth(100)
        save_btn.clicked.connect(self._on_save_btn_clicked)
        btn_layout.addWidget(save_btn)

        main_layout.addLayout(btn_layout)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent, f=Qt.WindowType.Tool)
        self.setWindowTitle("Settings")
        self.resize(560, 600)
        self._ui_message = g_i18n
        self.setup_ui()

    # ---------- event callbacks ----------

    def _on_language_changed(self, index: int) -> None:
        new_lang = _LANGUAGES[index]
        self._ui_message = _load_i18n(new_lang)
        QWidget().setLayout(self.layout())
        self.setLayout(None)
        self.setup_ui()
        self.lang_combo.blockSignals(True)
        self.lang_combo.setCurrentIndex(_LANGUAGES.index(new_lang))
        self.lang_combo.blockSignals(False)

    def _on_save_btn_clicked(self) -> None:

        data = _converter.unstructure(g_settings)

        data["language"] = _LANGUAGES[self.lang_combo.currentIndex()]

        data["metadata_directory"] = self.metadata_dir_widget.line_edit.text()
        data["resource_directory"] = self.resource_dir_widget.line_edit.text()

        data["ui_color_theme"] = _UI_COLOR_THEMES[self.theme_combo.currentIndex()]
        data["ui_font_size"] = self.font_size_spin.value()
        data["ui_font_family"] = self.font_family_edit.text()

        data["log_level"] = _LOG_LEVELS[self.log_level_combo.currentIndex()]

        data["cov_sources"] = self.cov_sources_edit.text()
        data["cov_country"] = self.cov_country_edit.text()

        data["lastfm_api_key"] = self.lastfm_key_edit.text()

        data["ffmpeg_bin_path"] = self.ffmpeg_widget.line_edit.text()
        data["ffprobe_bin_path"] = self.ffprobe_widget.line_edit.text()
        data["pngquant_bin_path"] = self.pngquant_widget.line_edit.text()
        data["libarchive_bin_path"] = self.libarchive_widget.line_edit.text()
        data["winrar_bin_path"] = self.winrar_widget.line_edit.text()
        data["pgsql_bin_path"] = self.pgsql_widget.line_edit.text()

        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=4))

        self.close()

    # ---------- helpers ----------

    def _create_path_picker(self, default_val: str, is_dir: bool = False) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        line_edit = QLineEdit(default_val)
        btn = QPushButton("📂")
        btn.setFixedWidth(60)

        def browse():
            if is_dir:
                path = QFileDialog.getExistingDirectory(self, "Select Folder", line_edit.text())
            else:
                path, _ = QFileDialog.getOpenFileName(self, "Select File", line_edit.text())
            if path:
                line_edit.setText(path)

        btn.clicked.connect(browse)
        layout.addWidget(line_edit)
        layout.addWidget(btn)

        container.line_edit = line_edit
        return container


