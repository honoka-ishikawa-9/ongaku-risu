import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit,
    QLabel, QPlainTextEdit
)


class DemoWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QShortcut + 静默清空 Demo")
        self.resize(480, 360)

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("在输入框里打字，然后按 Esc 清空（不会触发 textChanged）："))

        self.line_edit = QLineEdit()
        self.line_edit.setPlaceholderText("输入点什么...")
        layout.addWidget(self.line_edit)

        # 连接 textChanged —— 用于观察是否被触发
        self.line_edit.textChanged.connect(self.on_text_changed)

        layout.addWidget(QLabel("日志："))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log)

        # 关键：QShortcut 绑定 Escape
        # activated 是 QShortcut 的信号，直接连到槽函数即可
        QShortcut(Qt.Key.Key_Escape, self, self.clear_silently)

    def on_text_changed(self, text: str):
        self.log.appendPlainText(f"[textChanged] 当前内容: {text!r}")

    def clear_silently(self):
        """清空 QLineEdit，但不触发 textChanged"""
        self.log.appendPlainText("[Esc] 触发静默清空")
        self.line_edit.blockSignals(True)
        self.line_edit.clear()
        self.line_edit.blockSignals(False)
        self.log.appendPlainText("[Esc] 清空完成（textChanged 未被触发）")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = DemoWindow()
    w.show()
    sys.exit(app.exec())