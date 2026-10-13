import ctypes
import os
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

from src.core.settings import g_settings, SETTINGS_FILE
from src.core.console import c_print
from src.core.i18n import g_message
from src.core.kanban import Kanban
from src.gui.notify import init_notifier
from src.gui.main_window import MainWindow
from src.gui.color_theme import current_theme
from src.gui.app_context import app_context
from src.gui.settings_window import SettingsWindow
from src.operations.health_check import health_check
from src.utils import read_keyboard


if __name__ == "__main__":

    app = QApplication([])
    app.setWindowIcon(QIcon("./assets/icon.png"))

    QApplication.setStyle("Fusion")

    if 1 or not SETTINGS_FILE.is_file():
        window = SettingsWindow()
        window.show()
        app.exec()

    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        check_result, kanban = health_check()
        if not check_result:
            c_print(g_message.OP_20260805_090001)
            read_keyboard()
        ctypes.windll.user32.ShowWindow(hwnd, 0)
    else:
        kanban = Kanban(g_settings.metadata_directory, g_settings.resource_directory)

    app_context.kanban = kanban

    current_theme.apply_theme(app)

    font = app.font()
    g_settings.ui_font_size and font.setPointSize(g_settings.ui_font_size)
    g_settings.ui_font_family and font.setFamily(g_settings.ui_font_family)
    app.setFont(font)

    main_window = MainWindow()
    init_notifier(main_window)

    screen = app.screens()[0]
    screen_geometry = screen.availableGeometry()
    main_window.resize(screen_geometry.width(), screen_geometry.height() * 0.5)
    main_window.move(screen_geometry.left(), screen_geometry.top())

    main_window.show()
    main_window.showMaximized()

    sys.exit(app.exec())




