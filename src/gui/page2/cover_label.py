import itertools
from io import BytesIO
from typing import Optional

from PIL import Image
from PySide6.QtCore import Qt, QEvent, QObject, Signal, QByteArray, QBuffer
from PySide6.QtGui import (QPixmap, QPainter, QColor, QPaintEvent, QBrush, QShortcut, QKeySequence,
                           QGuiApplication, QFont)
from PySide6.QtWidgets import QGraphicsOpacityEffect, QLabel, QWidget

from src.core.kanban import MetadataState
from src.gui.app_context import app_context
from src.gui.helpers import with_busy_cursor


_TRANSPARENT = 0.0
_TRANSLUCENT = 0.2
_OPAQUE = 1.0
_OPACITY_CYCLE = {_TRANSPARENT: _TRANSLUCENT, _TRANSLUCENT: _OPAQUE, _OPAQUE: _TRANSPARENT}


class CoverLabel(QLabel):

    image_pasted = Signal(bytes)

    def setup_event(self) -> None:
        app_context.pinned_ak_changed.connect(self._on_pinned_ak_changed)

    def setup_shortcut(self) -> None:
        QShortcut(QKeySequence("Ctrl+V"), self, self._on_shortcut_key_ctrl_v)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.pix: Optional[QPixmap] = None
        self.scaled_pix: Optional[QPixmap] = None
        self.image_info: Optional[str] = None

        self.opacity: float = _TRANSLUCENT
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        # cover label stay on top
        self.raise_()
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)

        # listen to parent's event
        parent is not None and parent.installEventFilter(self)

        self.setup_shortcut()
        self.setup_event()

    def toggle_opacity(self, val: Optional[float] = None) -> None:
        ak = app_context.pinned_ak

        # only toggle to translucent if no pinned_ak
        if not ak and val != _TRANSLUCENT:
            return

        self.opacity = _OPACITY_CYCLE.get(self.opacity, _TRANSLUCENT) if val is None else val
        self.opacity_effect.setOpacity(self.opacity)
        if self.opacity == 1:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        else:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        # when change to translucent/opaque
        if self.opacity and self.pix is None and ak and (ak.metadata_state & MetadataState.COVER_EXIST):
            self._load_cover()
            self._set_geometry()

        self.update()

    # ----------override ----------

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        # update geometry following parent
        if obj == self.parent():
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
                self._set_geometry()
        return super().eventFilter(obj, event)

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)

        if not app_context.pinned_ak:
            return

        margin = 5
        text_rect = self.rect().adjusted(margin, margin, -margin, -margin)
        painter = QPainter(self)

        if self.pix and self.opacity == _OPAQUE:
            painter.drawPixmap(0, 0, self.scaled_pix)

            font = painter.font()
            font.setPointSize(font.pointSize() + 2)
            text_flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap

            painter.setPen(Qt.GlobalColor.white)
            font.setWeight(QFont.Weight.Black)
            painter.setFont(font)
            painter.drawText(text_rect, text_flags, self.image_info)

            painter.setPen(Qt.GlobalColor.black)
            font.setWeight(QFont.Weight.Thin)
            painter.setFont(font)
            painter.drawText(text_rect, text_flags, self.image_info)

        elif not self.pix and self.opacity == _OPAQUE:
            painter.fillRect(self.rect(), QColor(200, 200, 200))
            brush = QBrush(QColor(100, 100, 100), Qt.BrushStyle.FDiagPattern)
            painter.fillRect(self.rect(), brush)

            painter.setPen(Qt.GlobalColor.black)
            font = painter.font()
            font.setPointSize(font.pointSize() + 2)
            painter.setFont(font)
            painter.drawText(text_rect, 
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, 
                             "Ctrl + V to paste image")

        elif self.pix and self.opacity == _TRANSLUCENT:
            painter.drawPixmap(0, 0, self.scaled_pix)

        else:
            pass

    # ---------- event callbacks ----------

    def _on_pinned_ak_changed(self) -> None:
        self.pix, self.scaled_pix, self.image_info = None, None, None

        ak = app_context.pinned_ak

        if not ak:
            self.toggle_opacity(_TRANSLUCENT)
        elif self.opacity and (ak.metadata_state & MetadataState.COVER_EXIST):
            self._load_cover()

        self._set_geometry()

        self.update()

    @with_busy_cursor
    def _on_shortcut_key_ctrl_v(self) -> None:
        # skip if transparent/translucent
        if not self.opacity == 1:
            return

        img = QGuiApplication.clipboard().image()
        if img.isNull():
            return
        img.bits()
        ba = QByteArray()
        buffer = QBuffer(ba)
        buffer.open(QBuffer.OpenModeFlag.WriteOnly)
        img.save(buffer, "PNG")
        self.image_pasted.emit(bytes(ba))

    # ---------- helpers ----------

    @with_busy_cursor
    def _load_cover(self) -> None:
        self.pix = QPixmap()
        self.scaled_pix = None
        cover_bytes = app_context.pinned_ak.read_path_bytes(app_context.pinned_ak.cover_path)
        self.pix.loadFromData(cover_bytes)

        with Image.open(BytesIO(cover_bytes)) as img:
            info = {"format": img.format, 
                    "mode": img.mode, "resolution": img.size, 
                    "file_size": "{:.2f} MiB".format(len(cover_bytes) / 1024 / 1024)}

        _len = max(map(len, info.keys()))
        self.image_info = "\n".join(f"{k.ljust(_len)}: {v}" for k, v in info.items())

    def _set_geometry(self) -> None:
        parent: QWidget = self.parent()

        if self.pix:
            # scale pix
            if not self.scaled_pix or (self.scaled_pix.width() != parent.width() and self.scaled_pix.height() != parent.height()):
                self.scaled_pix = self.pix.scaled(parent.size(), 
                                                Qt.AspectRatioMode.KeepAspectRatio, 
                                                Qt.TransformationMode.SmoothTransformation)
            self.resize(self.scaled_pix.size())
        else:
            l = min(parent.size().toTuple())
            self.resize(l, l)

        # geometry relative to the parent
        x = parent.width() - self.width()
        y = parent.height() - self.height()
        self.move(x, y)

