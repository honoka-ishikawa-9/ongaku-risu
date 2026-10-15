
import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel
)
from PySide6.QtCore import Qt

# 假设上面的代码保存为 main_window_notify.py
from src.gui.main_window_notify import (
    init_notifier,
    show_toast_msg, show_toast_msg_history
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Toast 弹窗 Demo")
        self.resize(800, 600)

        # 1. 初始化通知器（必须在主窗口创建后调用，且只调用一次）
        init_notifier(self)

        # 2. 构建界面
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        tip = QLabel("点击下面的按钮，会在窗口右下角弹出对应级别的消息：")
        tip.setStyleSheet("color: #666; font-size: 13px;")
        layout.addWidget(tip)

        # 按钮：信息 / 警告 / 错误
        btn_info = QPushButton("信息 (Info) - level 0")
        btn_warn = QPushButton("警告 (Warning) - level 1")
        btn_err  = QPushButton("错误 (Error) - level 2")

        btn_info.clicked.connect(
            lambda: show_toast_msg("这是一条普通信息消息", 0)
        )
        btn_warn.clicked.connect(
            lambda: show_toast_msg("这是一条警告消息！", 1)
        )
        btn_err.clicked.connect(
            lambda: show_toast_msg("这是一条错误消息！！", 2)
        )

        # 额外：连续弹多条，演示堆叠和自动消失
        btn_multi = QPushButton("连续弹 3 条 (演示堆叠)")
        btn_multi.clicked.connect(self._on_multi)

        for b in (btn_info, btn_warn, btn_err, btn_multi):
            b.setMinimumHeight(36)
            layout.addWidget(b)

        layout.addStretch()

    def _on_multi(self):
        # 连续弹出多条消息，观察右下角堆叠效果
        show_toast_msg("第一条：信息", 0)
        show_toast_msg("第二条：警告", 1)
        show_toast_msg("第三条：错误反反复复烦烦烦烦烦烦烦烦烦烦烦烦", 2)

        show_toast_msg_history()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
