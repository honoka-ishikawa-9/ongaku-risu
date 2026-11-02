from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QPushButton,
    QMessageBox, QAbstractItemView, QHeaderView, QFrame, QTableView, QDialog
)


class KVCheckDialog(QDialog):

    def setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.table = QTableWidget()
        self.table.setColumnCount(3)

        # horizontal header
        header = self.table.horizontalHeader()
        # ResizeMode of each column
        column_modes = [QHeaderView.ResizeMode.Fixed, QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.Stretch]
        [header.setSectionResizeMode(i, m) for i, m in enumerate(column_modes)]

        self.table.setColumnWidth(0, 40)

        self.table.verticalHeader().setVisible(False)

        self.table.setFrameShape(QFrame.Shape.NoFrame)
        self.table.setEditTriggers(QTableView.EditTrigger.DoubleClicked)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerItem)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        self.btn_select_all = QPushButton("☑")
        self.btn_select_none = QPushButton("☐")
        self.btn_confirm = QPushButton("OK")

        btn_layout.addWidget(self.btn_select_all)
        btn_layout.addWidget(self.btn_select_none)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_confirm)

        layout.addLayout(btn_layout)

    def setup_event(self) -> None:
        self.btn_select_all.clicked.connect(self._on_select_all)
        self.btn_select_none.clicked.connect(self._on_select_none)
        self.btn_confirm.clicked.connect(self._on_confirm)
        self.table.cellClicked.connect(self._on_table_cell_clicked)

    def __init__(self, parent: Optional[QWidget] = None, 
                 data: dict = {}, k_header: str = "Key", v_header: str = "Val") -> None:
        super().__init__(parent)

        font = self.font()
        font.setPointSize(font.pointSize() - 1)
        self.setFont(font)

        self.setWindowTitle("Check")
        self.resize(700, 400)

        self.setup_ui()
        self.setup_event()

        self.check_results: list[bool] = []
        """User check results."""
        self.checked_data: dict = {}
        """Result data that checked by user tick."""

        # fill data
        self.table.setHorizontalHeaderLabels(["", k_header, v_header])
        self.table.setRowCount(len(data))
        for row, (key, value) in enumerate(data.items()):
            chk_item = QTableWidgetItem()
            chk_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            chk_item.setCheckState(Qt.CheckState.Checked)
            self.table.setItem(row, 0, chk_item)

            key_item = QTableWidgetItem(str(key))
            key_item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.table.setItem(row, 1, key_item)

            val_item = QTableWidgetItem(str(value))
            val_item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.table.setItem(row, 2, val_item)

        self.show()

    # ---------- event callbacks ----------

    def _on_select_all(self) -> None:
        for row in range(self.table.rowCount()):
            self.table.item(row, 0).setCheckState(Qt.CheckState.Checked)

    def _on_select_none(self) -> None:
        for row in range(self.table.rowCount()):
            self.table.item(row, 0).setCheckState(Qt.CheckState.Unchecked)

    def _on_confirm(self) -> None:
        self.check_results = []
        self.checked_data = {}
        for row in range(self.table.rowCount()):
            chk_item = self.table.item(row, 0)
            key_item = self.table.item(row, 1)
            val_item = self.table.item(row, 2)
            if chk_item.checkState() == Qt.CheckState.Checked:
                self.check_results.append(True)
                self.checked_data[key_item.text()] = val_item.text()
            else:
                self.check_results.append(False)
        self.accept()

    def _on_table_cell_clicked(self, row: int, col: int) -> None:
        if col != 0:
            return

        item = self.table.item(row, 0)
        if item is None:
            return

        if item.checkState() == Qt.CheckState.Checked:
            item.setCheckState(Qt.CheckState.Unchecked)
        else:
            item.setCheckState(Qt.CheckState.Checked)



