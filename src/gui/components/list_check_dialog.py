from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QPushButton,
    QMessageBox, QAbstractItemView, QHeaderView, QFrame, QTableView, QDialog
)
from typing import Optional


class ListCheckDialog(QDialog):

    def setup_ui(self) -> None:
        fh = self.fontMetrics().height()

        layout = QVBoxLayout(self)

        self.table = QTableWidget()
        self.table.setColumnCount(2)

        # horizontal header
        header = self.table.horizontalHeader()
        # ResizeMode of each column
        column_modes = [QHeaderView.ResizeMode.Fixed, QHeaderView.ResizeMode.Stretch]
        [header.setSectionResizeMode(i, m) for i, m in enumerate(column_modes)]

        self.table.setColumnWidth(0, 40)

        # horizontal header
        header = self.table.verticalHeader()
        header.setVisible(False)
        header.setDefaultSectionSize(fh*2.5)

        self.table.setFrameShape(QFrame.Shape.NoFrame)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerItem)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        self.btn_select_all = QPushButton("☑")
        self.btn_confirm = QPushButton("OK")

        btn_layout.addWidget(self.btn_select_all)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_confirm)

        layout.addLayout(btn_layout)

    def setup_event(self) -> None:
        self.btn_select_all.clicked.connect(self._on_select_all)
        self.btn_confirm.clicked.connect(self._on_confirm)
        self.table.cellClicked.connect(self._on_table_cell_clicked)

    def __init__(self, parent: Optional[QWidget] = None, 
                 _list: list[str] = [], list_header: str = "") -> None:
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

        # fill data
        self.table.setHorizontalHeaderLabels(["", list_header])
        self.table.setRowCount(len(_list))
        for row, value in enumerate(_list):
            chk_item = QTableWidgetItem()
            chk_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            chk_item.setCheckState(Qt.CheckState.Checked)
            self.table.setItem(row, 0, chk_item)

            val_item = QTableWidgetItem(str(value))
            val_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 1, val_item)

        self.show()

    # ---------- event callbacks ----------

    def _on_select_all(self) -> None:
        opposite_state = Qt.CheckState.Checked if self.btn_select_all.text() == "☐" else Qt.CheckState.Unchecked
        for row in range(self.table.rowCount()):
            self.table.item(row, 0).setCheckState(opposite_state)
        self.btn_select_all.setText("☑" if self.btn_select_all.text() == "☐" else "☐")

    def _on_confirm(self) -> None:
        self.check_results = []
        for row in range(self.table.rowCount()):
            chk_item = self.table.item(row, 0)
            if chk_item.checkState() == Qt.CheckState.Checked:
                self.check_results.append(True)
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



