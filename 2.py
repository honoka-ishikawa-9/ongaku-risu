import sys
import ctypes
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QLabel
)


class ConsoleToggleDemo(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("显示/隐藏终端 Demo")
        self.resize(320, 160)

        # 获取当前进程关联的控制台窗口句柄
        self.hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        self.console_visible = True  # 记录当前终端状态

        self.label = QLabel("终端当前状态：显示")
        self.btn = QPushButton("隐藏终端")
        self.btn.clicked.connect(self.toggle_console)

        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.addWidget(self.btn)

    def toggle_console(self):
        if not self.hwnd:
            self.label.setText("未找到控制台窗口（可能以 pythonw 启动）")
            return

        if self.console_visible:
            ctypes.windll.user32.ShowWindow(self.hwnd, 0)  # SW_HIDE
            self.label.setText("终端当前状态：隐藏")
            self.btn.setText("显示终端")
        else:
            ctypes.windll.user32.ShowWindow(self.hwnd, 5)  # SW_SHOW
            self.label.setText("终端当前状态：显示")
            self.btn.setText("隐藏终端")

        self.console_visible = not self.console_visible


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ConsoleToggleDemo()
    window.show()
    sys.exit(app.exec())