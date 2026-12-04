import webbrowser

from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut, QIcon
from PySide6.QtWidgets import QGridLayout, QLineEdit, QDialog, QWidget, QPushButton
from typing import Optional

from src.core.i18n import g_i18n
from src.gui.page_search.repo_table_view import RepoTableView
from src.gui.app_context import app_context


class PageSearchDialog(QDialog):

    def setup_ui(self) -> None:
        self.setWindowTitle("Search")

        fh = self.fontMetrics().height()

        grid_layout = QGridLayout()
        self.setLayout(grid_layout)
        grid_layout.setSpacing(1)
        grid_layout.setContentsMargins(0, 0, 0, 0)

        self.name_field = QLineEdit()
        self.name_field.setPlaceholderText(g_i18n.UI_20261203_113505)
        grid_layout.addWidget(self.name_field, 0, 0, 1, 1)

        self.author_field = QLineEdit()
        self.author_field.setPlaceholderText(g_i18n.UI_20261203_113506)
        grid_layout.addWidget(self.author_field, 0, 2, 1, 1)

        self.repo_btn = QPushButton(QIcon(f"{app_context.ASSETS_DIRECTORY}/github.png"), "", parent=self)
        self.repo_btn.setToolTip(g_i18n.UI_20261203_113507)
        self.repo_btn.setFixedSize(fh*1.5, fh*1.5)
        self.repo_btn.setIconSize(self.repo_btn.size())
        grid_layout.addWidget(self.repo_btn, 0, 4, 1, 1)

        self.repo_table_view = RepoTableView()
        grid_layout.addWidget(self.repo_table_view, 1, 0, 1, 5)

        col_stretch = [6, 3, 3, 2, 1]
        [grid_layout.setColumnStretch(i, s) for i, s in enumerate(col_stretch) if s]

    def setup_event(self) -> None:
        # search field event
        self.name_field.textChanged.connect(lambda t: self.repo_table_view.item_model.set_filter(0, t))
        self.author_field.textChanged.connect(lambda t: self.repo_table_view.item_model.set_filter(2, t))
        self.repo_btn.clicked.connect(lambda: webbrowser.open("https://github.com/honoka-ishikawa-9/ongaku-metadata"))

    def setup_shortcut(self) -> None:
        QShortcut(Qt.Key.Key_Escape, self, lambda: [x.clear() for x in [self.name_field, self.author_field]])

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()

