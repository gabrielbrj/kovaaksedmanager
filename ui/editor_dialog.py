"""Dialog to create/edit a playlist"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTextEdit, QPushButton, QListWidget, QListWidgetItem,
    QSpinBox, QFrame, QMessageBox, QSplitter, QWidget,
    QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from core.playlist import Playlist, PlaylistEntry
from core.workers import SearchScenariosWorker
from api.client import KovaaksClient


class PlaylistEditorDialog(QDialog):
    playlist_saved = pyqtSignal(Playlist)

    def __init__(self, client: KovaaksClient, playlist: Playlist = None, parent=None):
        super().__init__(parent)
        self.client = client
        self.playlist = playlist or Playlist(name="Nova Playlist")
        self._search_worker = None
        self.setWindowTitle("Editor de Playlist")
        self.setMinimumSize(820, 600)
        self._build_ui()
        self._load_playlist()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Title row
        title_lbl = QLabel("✏️ Editor de Playlist")
        title_lbl.setObjectName("panel_title")
        layout.addWidget(title_lbl)

        # Playlist metadata
        meta_frame = QFrame()
        meta_frame.setObjectName("card")
        meta_layout = QHBoxLayout(meta_frame)
        meta_layout.setContentsMargins(12, 10, 12, 10)

        name_col = QVBoxLayout()
        name_col.addWidget(QLabel("Nome da Playlist"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Ex: Minha Rotina de Aim")
        name_col.addWidget(self.name_input)
        meta_layout.addLayout(name_col, 3)

        desc_col = QVBoxLayout()
        desc_col.addWidget(QLabel("Descrição (opcional)"))
        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("Breve descrição...")
        desc_col.addWidget(self.desc_input)
        meta_layout.addLayout(desc_col, 4)
        layout.addWidget(meta_frame)

        # Splitter: entry list | scenario search
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: playlist entries
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.addWidget(self._lbl("Cenários na Playlist"))
        self.entry_count_lbl = QLabel("0 cenários")
        self.entry_count_lbl.setObjectName("card_meta")
        hdr.addWidget(self.entry_count_lbl, alignment=Qt.AlignmentFlag.AlignRight)
        left_layout.addLayout(hdr)

        self.entries_list = QListWidget()
        self.entries_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.entries_list.setAlternatingRowColors(False)
        left_layout.addWidget(self.entries_list)

        entry_btns = QHBoxLayout()
        self.btn_remove = QPushButton("🗑 Remover")
        self.btn_remove.setObjectName("btn_danger")
        self.btn_remove.clicked.connect(self._remove_entry)
        entry_btns.addWidget(self.btn_remove)

        self.btn_move_up = QPushButton("↑")
        self.btn_move_up.clicked.connect(self._move_up)
        entry_btns.addWidget(self.btn_move_up)

        self.btn_move_down = QPushButton("↓")
        self.btn_move_down.clicked.connect(self._move_down)
        entry_btns.addWidget(self.btn_move_down)
        left_layout.addLayout(entry_btns)

        # Runs spinner for selected item
        runs_row = QHBoxLayout()
        runs_row.addWidget(QLabel("Runs do cenário selecionado:"))
        self.runs_spin = QSpinBox()
        self.runs_spin.setMinimum(1)
        self.runs_spin.setMaximum(99)
        self.runs_spin.setValue(1)
        self.runs_spin.valueChanged.connect(self._update_runs)
        runs_row.addWidget(self.runs_spin)
        left_layout.addLayout(runs_row)

        splitter.addWidget(left)

        # Right: scenario search
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        right_layout.addWidget(self._lbl("Buscar Cenários"))
        search_row = QHBoxLayout()
        self.scenario_search = QLineEdit()
        self.scenario_search.setPlaceholderText("Nome do cenário...")
        self.scenario_search.returnPressed.connect(self._search_scenarios)
        search_row.addWidget(self.scenario_search)
        btn_search = QPushButton("Buscar")
        btn_search.setObjectName("btn_primary")
        btn_search.clicked.connect(self._search_scenarios)
        search_row.addWidget(btn_search)
        right_layout.addLayout(search_row)

        self.scenario_list = QListWidget()
        self.scenario_list.itemDoubleClicked.connect(self._add_scenario)
        right_layout.addWidget(self.scenario_list)

        btn_add = QPushButton("➕ Adicionar à Playlist")
        btn_add.setObjectName("btn_primary")
        btn_add.clicked.connect(self._add_scenario_selected)
        right_layout.addWidget(btn_add)

        # Manual add
        manual_row = QHBoxLayout()
        self.manual_input = QLineEdit()
        self.manual_input.setPlaceholderText("Digitar nome manualmente...")
        self.manual_input.returnPressed.connect(self._add_manual)
        manual_row.addWidget(self.manual_input)
        btn_manual = QPushButton("+ Manual")
        btn_manual.clicked.connect(self._add_manual)
        manual_row.addWidget(btn_manual)
        right_layout.addLayout(manual_row)

        splitter.addWidget(right)
        splitter.setSizes([420, 380])
        layout.addWidget(splitter)

        # Bottom buttons
        btn_row = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()

        btn_save = QPushButton("💾 Salvar Playlist")
        btn_save.setObjectName("btn_primary")
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

        self.entries_list.currentRowChanged.connect(self._on_entry_selected)

    def _lbl(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("font-weight: 600; color: #94a3b8; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px;")
        return lbl

    def _load_playlist(self):
        self.name_input.setText(self.playlist.name)
        self.desc_input.setText(self.playlist.description)
        self._refresh_entries_list()

    def _refresh_entries_list(self):
        self.entries_list.clear()
        for i, entry in enumerate(self.playlist.entries):
            item = QListWidgetItem(f"{i+1:02d}. {entry.scenarioName}  ×{entry.numberOfRuns}")
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.entries_list.addItem(item)
        self.entry_count_lbl.setText(f"{len(self.playlist.entries)} cenários")

    def _on_entry_selected(self, row: int):
        if 0 <= row < len(self.playlist.entries):
            self.runs_spin.blockSignals(True)
            self.runs_spin.setValue(self.playlist.entries[row].numberOfRuns)
            self.runs_spin.blockSignals(False)

    def _update_runs(self, val: int):
        row = self.entries_list.currentRow()
        if 0 <= row < len(self.playlist.entries):
            self.playlist.entries[row].numberOfRuns = val
            self._refresh_entries_list()
            self.entries_list.setCurrentRow(row)

    def _remove_entry(self):
        row = self.entries_list.currentRow()
        if 0 <= row < len(self.playlist.entries):
            self.playlist.entries.pop(row)
            self._refresh_entries_list()

    def _move_up(self):
        row = self.entries_list.currentRow()
        if row > 0:
            self.playlist.entries[row], self.playlist.entries[row-1] = \
                self.playlist.entries[row-1], self.playlist.entries[row]
            self._refresh_entries_list()
            self.entries_list.setCurrentRow(row-1)

    def _move_down(self):
        row = self.entries_list.currentRow()
        if row < len(self.playlist.entries) - 1:
            self.playlist.entries[row], self.playlist.entries[row+1] = \
                self.playlist.entries[row+1], self.playlist.entries[row]
            self._refresh_entries_list()
            self.entries_list.setCurrentRow(row+1)

    def _search_scenarios(self):
        q = self.scenario_search.text().strip()
        if not q:
            return
        if not self.client.is_logged_in():
            self.scenario_list.clear()
            self.scenario_list.addItem("⚠ Faça login para buscar cenários online")
            return
        self.scenario_list.clear()
        self.scenario_list.addItem("Buscando...")
        self._search_worker = SearchScenariosWorker(self.client, q)
        self._search_worker.success.connect(self._on_scenarios_found)
        self._search_worker.error.connect(self._on_search_error)
        self._search_worker.start()

    def _on_scenarios_found(self, data: dict):
        self.scenario_list.clear()
        items = data.get("data", data.get("scenarios", data.get("items", [])))
        if not items:
            self.scenario_list.addItem("Nenhum cenário encontrado")
            return
        for s in items:
            name = s.get("scenarioName", s.get("name", ""))
            if name:
                item = QListWidgetItem(name)
                item.setData(Qt.ItemDataRole.UserRole, name)
                self.scenario_list.addItem(item)

    def _on_search_error(self, msg: str):
        self.scenario_list.clear()
        self.scenario_list.addItem(f"Erro: {msg}")

    def _add_scenario(self, item: QListWidgetItem):
        name = item.data(Qt.ItemDataRole.UserRole) or item.text()
        if name and not name.startswith(("Buscando", "Nenhum", "Erro", "⚠")):
            self.playlist.entries.append(PlaylistEntry(scenarioName=name))
            self._refresh_entries_list()
            self.entries_list.setCurrentRow(len(self.playlist.entries) - 1)

    def _add_scenario_selected(self):
        item = self.scenario_list.currentItem()
        if item:
            self._add_scenario(item)

    def _add_manual(self):
        name = self.manual_input.text().strip()
        if name:
            self.playlist.entries.append(PlaylistEntry(scenarioName=name))
            self._refresh_entries_list()
            self.manual_input.clear()
            self.entries_list.setCurrentRow(len(self.playlist.entries) - 1)

    def _save(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Nome obrigatório", "Dê um nome à playlist.")
            return
        if not self.playlist.entries:
            QMessageBox.warning(self, "Playlist vazia", "Adicione pelo menos um cenário.")
            return
        self.playlist.name = name
        self.playlist.description = self.desc_input.text().strip()
        self.playlist_saved.emit(self.playlist)
        self.accept()
