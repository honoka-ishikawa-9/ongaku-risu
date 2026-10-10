
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QHBoxLayout,
    QLineEdit, QMainWindow, QPushButton, QSpinBox, QVBoxLayout, QWidget
)

from src.core.i18n import g_message
from src.core.settings import g_settings, _LOG_LEVELS, _LANGUAGES, _COLOR_THEMES


class SettingsWindow(QMainWindow):

    def setup_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(30, 15, 30, 15)
        main_layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(10)

        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["English", "简体中文","日本語", "한국어", 
                                  "Español", "Français", "Deutsch", "Italiano", 
                                  "Português", "Русский"])
        self.lang_combo.setCurrentIndex(_LANGUAGES.index(g_settings.language))
        form.addRow(g_message.SET_20260131_090301, self.lang_combo)

        self.metadata_dir_widget = self._create_path_picker(g_settings.metadata_directory, is_dir=True)
        form.addRow(g_message.SET_20260131_090303, self.metadata_dir_widget)

        self.resource_dir_widget = self._create_path_picker(g_settings.resource_directory, is_dir=True)
        form.addRow(g_message.SET_20260131_090304, self.resource_dir_widget)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["☀️", "🌙"])
        self.theme_combo.setCurrentIndex(_COLOR_THEMES.index(g_settings.ui_color_theme))
        form.addRow(g_message.SET_20260131_090306, self.theme_combo)

        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(6, 15)
        self.font_size_spin.setValue(g_settings.ui_font_size)
        form.addRow(g_message.SET_20260131_090307, self.font_size_spin)

        self.font_family_edit = QLineEdit(g_settings.ui_font_family)
        form.addRow(g_message.SET_20260131_090308, self.font_family_edit)

        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["█████ 10", "▓▓▓▓▓ 20", "░░░░░ 30"])
        self.log_level_combo.setCurrentIndex(_LOG_LEVELS.index(g_settings.log_level))
        form.addRow(g_message.SET_20261007_081300, self.log_level_combo)

        self.cov_sources_edit = QLineEdit(g_settings.ui_cov_sources)
        form.addRow(g_message.SET_20260131_090310, self.cov_sources_edit)

        self.cov_country_edit = QLineEdit(g_settings.ui_cov_country)
        form.addRow(g_message.SET_20260817_093201, self.cov_country_edit)

        self.lastfm_key_edit = QLineEdit(g_settings.lastfm_api_key)
        form.addRow(g_message.SET_20260817_093209, self.lastfm_key_edit)

        self.ffmpeg_widget = self._create_path_picker(g_settings.ffmpeg_bin_path)
        form.addRow(g_message.SET_20260817_093202, self.ffmpeg_widget)

        self.ffprobe_widget = self._create_path_picker(g_settings.ffprobe_bin_path)
        form.addRow(g_message.SET_20260817_093203, self.ffprobe_widget)

        self.pngquant_widget = self._create_path_picker(g_settings.pngquant_bin_path)
        form.addRow(g_message.SET_20260817_093204, self.pngquant_widget)

        self.libarchive_widget = self._create_path_picker(g_settings.libarchive_bin_path)
        form.addRow(g_message.SET_20260817_093207, self.libarchive_widget)

        self.winrar_widget = self._create_path_picker(g_settings.winrar_bin_path)
        form.addRow(g_message.SET_20260817_093205, self.winrar_widget)

        self.pgsql_widget = self._create_path_picker(g_settings.pgsql_bin_path, is_dir=True)
        form.addRow(g_message.SET_20260817_093206, self.pgsql_widget)

        self.pgsql_widget = self._create_path_picker(g_settings.winterm_bin_path, is_dir=True)
        form.addRow(g_message.SET_20260817_093212, self.pgsql_widget)

        main_layout.addLayout(form)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        save_btn = QPushButton("OK")
        save_btn.setFixedWidth(100)
        save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(save_btn)

        main_layout.addLayout(btn_layout)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Settings")
        self.resize(560, 680)
        self.setup_ui()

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

        # add `line_edit` as the property of container
        container.line_edit = line_edit
        return container

    def _save_settings(self) -> None:
        g_settings.language = _LANGUAGES[self.lang_combo.currentIndex()]

        g_settings.metadata_directory = self.metadata_dir_widget.line_edit.text()
        g_settings.resource_directory = self.resource_dir_widget.line_edit.text()

        g_settings.ui_color_theme = _COLOR_THEMES[self.theme_combo.currentIndex()]
        g_settings.ui_font_size = self.font_size_spin.value()
        g_settings.ui_font_family = self.font_family_edit.text()

        g_settings.log_level = _LOG_LEVELS[self.log_level_combo.currentIndex()]

        g_settings.ui_cov_sources = self.cov_sources_edit.text()
        g_settings.ui_cov_country = self.cov_country_edit.text()

        g_settings.lastfm_api_key = self.lastfm_key_edit.text()

        g_settings.ffmpeg_bin_path = self.ffmpeg_widget.line_edit.text()
        g_settings.ffprobe_bin_path = self.ffprobe_widget.line_edit.text()
        g_settings.pngquant_bin_path = self.pngquant_widget.line_edit.text()
        g_settings.libarchive_bin_path = self.libarchive_widget.line_edit.text()
        g_settings.winrar_bin_path = self.winrar_widget.line_edit.text()
        g_settings.pgsql_bin_path = self.pgsql_widget.line_edit.text()

        g_settings.save()

        self.close()


