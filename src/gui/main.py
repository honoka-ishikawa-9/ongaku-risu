import ctypes
import os
import pickle
import subprocess
import sys
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(executable.parent.parent.parent)
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from src.core.settings import g_settings
from src.core.kanban import Kanban
from src.core.logger import init_logger
from src.gui.main_window_notify import init_notifier
from src.gui.main_window import MainWindow
from src.gui.color_theme import current_theme
from src.gui.app_context import app_context, _ASSETS_DIRECTORY
from src.gui.settings_window import SettingsWindow
from src.workbench.health_check import health_check


if __name__ == "__main__":
    init_logger("kanban", g_settings.log_level)

    app = QApplication([])
    app.setWindowIcon(QIcon(f"{_ASSETS_DIRECTORY}/icon.png"))

    QApplication.setStyle("Fusion")

    current_theme.apply_theme(app)

    font = app.font()
    g_settings.ui_font_size and font.setPointSize(g_settings.ui_font_size)
    g_settings.ui_font_family and font.setFamily(g_settings.ui_font_family)
    app.setFont(font)

    # ask for metadata_directory and resource_directory
    if not g_settings.metadata_directory or not g_settings.resource_directory:
        settings_window = SettingsWindow()
        settings_window.show()
        settings_window.exec()

    if not g_settings.metadata_directory or not g_settings.resource_directory:
        sys.exit(0)

    # load kanban
    if executable.suffix == ".py":
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        _, _kanban = health_check()
        ctypes.windll.user32.ShowWindow(hwnd, 0)
    else:
        process = subprocess.run("./health_check.exe")
        if process.returncode == 0:
            # health_check succeeded
            _kanban = pickle.loads(Path("./tmp/kanban").read_bytes())
            Path("./tmp/kanban").unlink()
        elif process.returncode == 999:
            # health_check failed, but program was running normally
            _kanban = Kanban(g_settings.metadata_directory, g_settings.resource_directory)
        else:
            # health_check program raise exception
            sys.exit(0)

    main_window = MainWindow()
    init_notifier(main_window)

    screen = app.screens()[0]
    screen_geometry = screen.availableGeometry()
    main_window.resize(screen_geometry.width(), screen_geometry.height() * 0.5)
    main_window.move(screen_geometry.left(), screen_geometry.top())

    main_window.show()
    main_window.showMaximized()

    app_context.kanban = _kanban

    # fetch mdf_repo_info
    app_context.fetch_mdf_repo_info()

    sys.exit(app.exec())




