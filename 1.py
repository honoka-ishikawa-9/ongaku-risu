import sys
import subprocess
from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("调起外部命令行 Demo")
        self.resize(400, 200)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("点击按钮弹出一个独立窗口"))

        btn = QPushButton("打开 独立窗口")
        btn.clicked.connect(self.open_external_software)
        layout.addWidget(btn)

        self.process = QProcess(self)
        self.process.finished.connect(self.on_external_finished)

    def open_external_software(self):
        # 程序路径 + 参数分别传，避免路径有空格时出错
        self.process.start(r"C:\Program Files\Notepad--\Notepad--.exe", [])
        if not self.process.waitForStarted(3000):
            print("启动失败:", self.process.errorString())

    def on_external_finished(self, exitCode, exitStatus):
        print(f"外部程序结束，exitCode={exitCode}, status={exitStatus}")
        # 这里写"用户用完之后"要执行的逻辑


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
