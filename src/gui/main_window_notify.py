import logging
from datetime import datetime
from typing import Literal, Optional

from PySide6.QtCore import Qt, QTimer, QEvent, QObject
from PySide6.QtGui import QFontMetrics, QShowEvent, QTextCharFormat, QColor
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QSizePolicy, QMessageBox, QGridLayout, \
    QPlainTextEdit, QApplication, QDialog

from src.core.logger import logger

# =============================================================================
# MainWindow's Toast Message
# =============================================================================

INFO_LABEL_QSS = """
    /* 边框 1像素 实线 灰色半透明 */
    border: 1px solid rgba(192, 192, 192, 0.6);
    /* 圆角 */
    border-radius: 6px;
    /* 内边距 */
    padding: 4px;
"""

WARNING_LABEL_QSS = """
    /* 边框 1像素 实线 灰色半透明 */
    border: 1px solid rgba(192, 192, 192, 0.6);
    /* 圆角 */
    border-radius: 6px;
    /* 内边距 */
    padding: 4px;
    /* 黄色背景 */
    background-color: rgba(255, 204, 0, 0.5);
"""

ERROR_LABEL_QSS = """
    /* 边框 1像素 实线 灰色半透明 */
    border: 1px solid rgba(192, 192, 192, 0.6);
    /* 圆角 */
    border-radius: 6px;
    /* 内边距 */
    padding: 4px;
    /* 红色背景 */
    background-color: rgba(204, 51, 51, 0.5);
"""


class ToastNotifier(QWidget):

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)

        layout = QVBoxLayout()
        layout.setSpacing(5)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)

        # listen to parent's event
        parent.installEventFilter(self)

        # resize to 0 to avoid blocking parent
        self.resize(0, 0)

        self._history: list[tuple[str, int]] = []
        self._history_window = QPlainTextEdit()
        self._history_window.resize(400, 200)
        self._history_window.setReadOnly(True)
        self._history_window.setWindowTitle("History")
        self._history_window.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

    _LABEL_QSS = [INFO_LABEL_QSS, WARNING_LABEL_QSS, ERROR_LABEL_QSS]

    def show_message(self, text: str, level: Literal[0, 1, 2]) -> None:
        logger.log((logging.INFO, logging.WARNING, logging.ERROR)[level], "GUI: " + text)
        t = f"{datetime.now().strftime('%H:%M:%S')} {text}"
        self._history.append((t, level))
        text_label = QLabel(t, self)

        # remove message after
        QTimer.singleShot(8000, lambda: self._remove_message(text_label))

        # fixed height
        text_label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        text_label.setStyleSheet(self._LABEL_QSS[level])
        self.layout().addWidget(text_label)

        # show label before adjust size
        text_label.show()
        self.adjustSize()
        self._set_geometry()

    def show_message_history(self) -> None:
        self._history_window.clear()

        levels = ("Info", "Warning", "Error")
        colors = (QColor("#333333"), QColor("#b8860b"), QColor("#cc3333"))

        cursor = self._history_window.textCursor()
        cursor.beginEditBlock()
        for t, l in self._history:
            fmt = QTextCharFormat()
            fmt.setForeground(colors[l])
            cursor.insertText(f'[{levels[l]}] {t}\n', fmt)
        cursor.endEditBlock()

        self._history_window.verticalScrollBar().setValue(self._history_window.verticalScrollBar().maximum())
        self._history_window.show()

    # ----------override ----------

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        # adjust geometry
        if self.layout().count() and obj == self.parent():
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
                self._set_geometry()
        return super().eventFilter(obj, event)

    # ---------- helpers ----------

    def _remove_message(self, label: QLabel):
        self.layout().removeWidget(label)
        label.deleteLater()
        self.adjustSize()
        self._set_geometry()

    def _set_geometry(self):
        parent: QWidget = self.parent()
        # geometry relative to the parent
        x = parent.width() - self.width()
        y = parent.height() - self.height()
        self.move(x, y)


# =============================================================================
# Long Text QMessageBox
# =============================================================================

class LongMessageBox(QMessageBox):

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        # remove original QLabel
        layout: QGridLayout = self.layout()
        for i in reversed(range(layout.count())):
            item = layout.itemAt(i)
            widget = item.widget()
            if isinstance(widget, QLabel):
                layout.removeWidget(widget)
                widget.deleteLater()

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        self.text_edit = QPlainTextEdit()
        self.text_edit.setReadOnly(True)
        # no wrap line
        self.text_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        layout.addWidget(self.text_edit, 0, 0)

    def setText(self, text) -> None:
        self.text_edit.setPlainText(text)

    def showEvent(self, event: QShowEvent) -> None:
        self._adjust_size()
        super().showEvent(event)
        # show in the middle of screen
        self.move(QApplication.primaryScreen().availableGeometry().center() - self.rect().center())

    def _adjust_size(self) -> None:
        screen_geometry = QApplication.primaryScreen().availableGeometry()
        screen_width = screen_geometry.width()
        screen_height = screen_geometry.height()

        # text_edit adjust size according to text content
        fm = QFontMetrics(self.text_edit.font())
        lines = self.text_edit.toPlainText().split("\n")
        text_width = max((fm.horizontalAdvance(l) for l in lines))
        text_height = fm.lineSpacing() * (len(lines)+2)

        self.text_edit.setFixedSize(min(max(50, text_width + 50), screen_width*0.8),
                                    min(max(20, text_height + 30), screen_height*0.8))

        self.adjustSize()


# =============================================================================
# Public API
# =============================================================================


_main_window: Optional[QWidget] = None
_toast_notifier: Optional[ToastNotifier] = None


def init_notifier(main_window: QWidget) -> None:
    global _main_window, _toast_notifier
    _main_window = main_window
    _toast_notifier = ToastNotifier(parent=main_window)


def show_toast_msg(text: str, level: Literal[0, 1, 2] = 0) -> None:
    """
    Show the toast message in the lower right corner of the `_main_window`.

    :param text: 
    :param level: info 0, warnning 1, error 2
    """
    if _toast_notifier is None:
        return

    _toast_notifier.show_message(text, level)


def show_toast_msg_history() -> None:
    if _toast_notifier is None:
        return

    _toast_notifier.show_message_history()


def show_dialog_msg(text: str, level: Literal[0, 1, 2] = 0, title: str = "") -> None:
    """
    :param text: 
    :param level: info 0, warnning 1, error 2
    """
    msg = QMessageBox(_main_window)
    msg.setText(text)
    title = title or ("Info", "Warning", "Error")[level]
    msg.setWindowTitle(title)
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    # text selectable
    msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard)
    icon = (QMessageBox.Icon.Information, QMessageBox.Icon.Warning, QMessageBox.Icon.Critical)[level]
    msg.setIcon(icon)
    msg.exec()


def show_question_msg(text: str, title: str = "Confirm") -> bool:
    reply = QMessageBox.question(_main_window, title, text, 
                                 QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                 defaultButton=QMessageBox.StandardButton.No)
    return reply == QMessageBox.StandardButton.Yes


def show_dialog_long_msg(text: str, title: str = "Info") -> None:
    msg = LongMessageBox(_main_window)
    msg.setText(text)
    msg.setWindowTitle(title)
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    msg.exec()


def show_question_long_msg(text: str, title: str = "Confirm") -> bool:
    msg = LongMessageBox(_main_window)
    msg.setText(text)
    msg.setWindowTitle(title)
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes


