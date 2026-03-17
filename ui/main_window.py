"""Main application window"""
import json
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QListWidget, QListWidgetItem,
    QLineEdit, QStackedWidget, QFileDialog, QMessageBox,
    QScrollArea, QApplication, QSizePolicy, QSplitter
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor

from api.client import KovaaksClient
from core.playlist import Playlist, PlaylistManager, KovaaksPathFinder
from core.workers import SearchPlaylistsWorker, GetPlaylistDetailWorker
from ui.login_dialog import LoginDialog
from ui.editor_dialog import PlaylistEditorDialog


class NavButton(QPushButton):
    def __init__(self, icon: str, text: str, parent=None):
        super().__init__(f"  {icon}  {text}", parent)
        self.setObjectName("nav_btn")
        self.setFixedHeight(42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_active(self, active: bool):
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)


class PlaylistCard(QFrame):
    clicked = pyqtSignal(dict)

    def __init__(self, data: dict, parent=None):
        super().__init__(parent)
        self.data = data
        self.setObjectName("card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(88)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        name = self.data.get("playlistName", self.data.get("name", "Sem nome"))
        desc = self.data.get("description", "")
        scenarios = self.data.get("scenarioCount", self.data.get("scenarios", []))
        if isinstance(scenarios, list):
            count = len(scenarios)
        else:
            count = int(scenarios or 0)

        author = self.data.get("creator", self.data.get("author", {}) )
        if isinstance(author, dict):
            author_name = author.get("username", author.get("steamAccountName", ""))
        else:
            author_name = str(author) if author else ""

        top = QHBoxLayout()
        title_lbl = QLabel(name[:60] + ("…" if len(name) > 60 else ""))
        title_lbl.setObjectName("card_title")
        top.addWidget(title_lbl)
        top.addStretch()
        if count:
            badge = QLabel(f"{count} cenas")
            badge.setObjectName("badge_count")
            top.addWidget(badge)
        layout.addLayout(top)

        if desc:
            desc_lbl = QLabel(desc[:90] + ("…" if len(desc) > 90 else ""))
            desc_lbl.setObjectName("card_meta")
            layout.addWidget(desc_lbl)

        if author_name:
            auth_lbl = QLabel(f"por {author_name}")
            auth_lbl.setObjectName("card_meta")
            layout.addWidget(auth_lbl)

    def mousePressEvent(self, event):
        self.clicked.emit(self.data)
        super().mousePressEvent(event)


class LocalPlaylistCard(QFrame):
    edit_requested = pyqtSignal(Playlist)
    delete_requested = pyqtSignal(Playlist)

    def __init__(self, playlist: Playlist, parent=None):
        super().__init__(parent)
        self.playlist = playlist
        self.setObjectName("card")
        self.setFixedHeight(80)
        self._build()

    def _build(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)

        info = QVBoxLayout()
        title = QLabel(self.playlist.name[:55])
        title.setObjectName("card_title")
        info.addWidget(title)
        meta = QLabel(f"{self.playlist.scenario_count} cenários" +
                       (f"  •  {self.playlist.description[:40]}" if self.playlist.description else ""))
        meta.setObjectName("card_meta")
        info.addWidget(meta)
        layout.addLayout(info)
        layout.addStretch()

        btn_edit = QPushButton("✏ Editar")
        btn_edit.setFixedWidth(80)
        btn_edit.clicked.connect(lambda: self.edit_requested.emit(self.playlist))
        layout.addWidget(btn_edit)

        btn_del = QPushButton("🗑")
        btn_del.setObjectName("btn_danger")
        btn_del.setFixedWidth(36)
        btn_del.clicked.connect(lambda: self.delete_requested.emit(self.playlist))
        layout.addWidget(btn_del)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.client = KovaaksClient()
        self.playlist_manager = PlaylistManager()
        self.local_playlists: list[Playlist] = []
        self._search_worker = None
        self._detail_worker = None
        self._online_results: list[dict] = []
        self._online_page = 0
        self._status_timer = QTimer()
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(self._clear_status)

        self._detect_kovaaks_dir()
        self.setWindowTitle("KovaaKs Playlist Manager")
        self.setMinimumSize(1000, 680)
        self.resize(1100, 720)
        self._build_ui()
        self._load_local_playlists()
        self._nav_to(0)

    def _detect_kovaaks_dir(self):
        path = KovaaksPathFinder.find_playlists_dir()
        if path:
            self.playlist_manager.playlists_dir = path

    # ── UI construction ──────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        sidebar = self._build_sidebar()
        root.addWidget(sidebar)

        # Content stack + status bar
        right_panel = QVBoxLayout()
        right_panel.setContentsMargins(0, 0, 0, 0)
        right_panel.setSpacing(0)

        self.stack = QStackedWidget()
        self.stack.setObjectName("content_area")
        self.stack.addWidget(self._build_online_panel())   # 0
        self.stack.addWidget(self._build_local_panel())    # 1
        self.stack.addWidget(self._build_settings_panel()) # 2
        right_panel.addWidget(self.stack)

        # Status bar
        self.status_lbl = QLabel("Pronto")
        self.status_lbl.setObjectName("status_bar")
        self.status_lbl.setFixedHeight(24)
        right_panel.addWidget(self.status_lbl)

        right_w = QWidget()
        right_w.setLayout(right_panel)
        root.addWidget(right_w)

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        logo = QLabel("🎯 KovaaKs PM")
        logo.setObjectName("logo_label")
        layout.addWidget(logo)

        ver = QLabel("v1.0  •  Playlist Manager")
        ver.setObjectName("version_label")
        layout.addWidget(ver)

        div = QFrame()
        div.setObjectName("divider")
        layout.addWidget(div)
        layout.addSpacing(8)

        self._nav_buttons = []
        nav_items = [
            ("🌐", "Explorar Online"),
            ("📂", "Minhas Playlists"),
            ("⚙", "Configurações"),
        ]
        for i, (icon, label) in enumerate(nav_items):
            btn = NavButton(icon, label)
            btn.clicked.connect(lambda checked, idx=i: self._nav_to(idx))
            layout.addWidget(btn)
            self._nav_buttons.append(btn)

        layout.addStretch()

        # User panel
        self.user_panel = QFrame()
        self.user_panel.setObjectName("user_panel")
        user_layout = QVBoxLayout(self.user_panel)
        user_layout.setContentsMargins(12, 10, 12, 10)
        user_layout.setSpacing(3)

        self.user_name_lbl = QLabel("Não conectado")
        self.user_name_lbl.setObjectName("user_name_label")
        user_layout.addWidget(self.user_name_lbl)

        self.user_sub_lbl = QLabel("kovaaks.com")
        self.user_sub_lbl.setObjectName("user_sub_label")
        user_layout.addWidget(self.user_sub_lbl)

        self.btn_login = QPushButton("Fazer Login")
        self.btn_login.setObjectName("btn_primary")
        self.btn_login.setFixedHeight(30)
        self.btn_login.clicked.connect(self._open_login)
        user_layout.addWidget(self.btn_login)
        layout.addWidget(self.user_panel)

        return sidebar

    def _build_online_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        t = QLabel("Explorar Playlists")
        t.setObjectName("panel_title")
        title_col.addWidget(t)
        s = QLabel("Busque playlists do site oficial KovaaKs")
        s.setObjectName("panel_subtitle")
        title_col.addWidget(s)
        hdr.addLayout(title_col)
        hdr.addStretch()
        layout.addLayout(hdr)

        # Search bar
        search_row = QHBoxLayout()
        self.online_search_input = QLineEdit()
        self.online_search_input.setPlaceholderText("Buscar playlists (ex: Valorant, Overwatch, Smooth…)")
        self.online_search_input.setFixedHeight(38)
        self.online_search_input.returnPressed.connect(self._do_online_search)
        search_row.addWidget(self.online_search_input)
        btn_s = QPushButton("Buscar")
        btn_s.setObjectName("btn_primary")
        btn_s.setFixedHeight(38)
        btn_s.clicked.connect(self._do_online_search)
        search_row.addWidget(btn_s)
        layout.addLayout(search_row)

        # Results area (scrollable)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.online_results_widget = QWidget()
        self.online_results_layout = QVBoxLayout(self.online_results_widget)
        self.online_results_layout.setContentsMargins(0, 0, 0, 0)
        self.online_results_layout.setSpacing(8)
        self.online_results_layout.addStretch()
        scroll.setWidget(self.online_results_widget)
        layout.addWidget(scroll)

        # Pagination
        self.btn_load_more = QPushButton("Carregar mais...")
        self.btn_load_more.hide()
        self.btn_load_more.clicked.connect(self._load_more_online)
        layout.addWidget(self.btn_load_more, alignment=Qt.AlignmentFlag.AlignHCenter)

        return panel

    def _build_local_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        t = QLabel("Minhas Playlists")
        t.setObjectName("panel_title")
        title_col.addWidget(t)
        self.local_path_lbl = QLabel("Carregando…")
        self.local_path_lbl.setObjectName("panel_subtitle")
        title_col.addWidget(self.local_path_lbl)
        hdr.addLayout(title_col)
        hdr.addStretch()
        btn_new = QPushButton("➕ Nova Playlist")
        btn_new.setObjectName("btn_primary")
        btn_new.clicked.connect(self._create_playlist)
        hdr.addWidget(btn_new)
        layout.addLayout(hdr)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.local_results_widget = QWidget()
        self.local_results_layout = QVBoxLayout(self.local_results_widget)
        self.local_results_layout.setContentsMargins(0, 0, 0, 0)
        self.local_results_layout.setSpacing(8)
        self.local_results_layout.addStretch()
        scroll.setWidget(self.local_results_widget)
        layout.addWidget(scroll)

        return panel

    def _build_settings_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        t = QLabel("Configurações")
        t.setObjectName("panel_title")
        layout.addWidget(t)

        # KovaaKs directory card
        dir_card = QFrame()
        dir_card.setObjectName("card")
        dir_layout = QVBoxLayout(dir_card)
        dir_layout.setSpacing(8)

        dir_layout.addWidget(self._setting_lbl("📁 Pasta de Playlists do KovaaKs"))
        path_row = QHBoxLayout()
        self.dir_input = QLineEdit()
        self.dir_input.setPlaceholderText("Pasta de playlists não encontrada…")
        self.dir_input.setReadOnly(True)
        if self.playlist_manager.playlists_dir:
            self.dir_input.setText(str(self.playlist_manager.playlists_dir))
        path_row.addWidget(self.dir_input)
        btn_browse = QPushButton("Escolher…")
        btn_browse.clicked.connect(self._browse_dir)
        path_row.addWidget(btn_browse)
        btn_auto = QPushButton("🔍 Auto-detectar")
        btn_auto.clicked.connect(self._auto_detect)
        path_row.addWidget(btn_auto)
        dir_layout.addLayout(path_row)
        layout.addWidget(dir_card)

        # About card
        about_card = QFrame()
        about_card.setObjectName("card")
        about_layout = QVBoxLayout(about_card)
        about_layout.addWidget(self._setting_lbl("ℹ Sobre"))
        about_txt = QLabel(
            "KovaaKs Playlist Manager v1.0\n"
            "Crie, edite e importe playlists do site oficial.\n\n"
            "• Arraste cenários na lista para reordenar\n"
            "• Playlists são salvas como .json na pasta do jogo\n"
            "• Login necessário para busca online de cenários"
        )
        about_txt.setObjectName("card_meta")
        about_txt.setWordWrap(True)
        about_layout.addWidget(about_txt)
        layout.addWidget(about_card)

        layout.addStretch()
        return panel

    def _setting_lbl(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("font-weight: 600; color: #94a3b8; font-size: 12px;")
        return lbl

    # ── Navigation ────────────────────────────────────────────

    def _nav_to(self, idx: int):
        self.stack.setCurrentIndex(idx)
        for i, btn in enumerate(self._nav_buttons):
            btn.set_active(i == idx)
        if idx == 1:
            self._load_local_playlists()

    # ── Login ─────────────────────────────────────────────────

    def _open_login(self):
        if self.client.is_logged_in():
            if QMessageBox.question(
                self, "Sair", "Deseja sair da conta KovaaKs?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            ) == QMessageBox.StandardButton.Yes:
                self.client.logout()
                self._update_user_panel()
            return
        dlg = LoginDialog(self.client, self)
        dlg.login_success.connect(self._on_login_success)
        dlg.exec()

    def _on_login_success(self, data: dict):
        self._update_user_panel()
        self._set_status("✓ Login realizado com sucesso!")

    def _update_user_panel(self):
        if self.client.is_logged_in() and self.client.user_profile:
            profile = self.client.user_profile
            username = (
                profile.get("webapp", {}).get("username")
                or profile.get("steamAccountName")
                or "Usuário"
            )
            self.user_name_lbl.setText(username)
            plus = profile.get("kovaaksPlusActive", False)
            self.user_sub_lbl.setText("KovaaKs+" if plus else "Conta gratuita")
            self.btn_login.setText("Sair")
            self.btn_login.setObjectName("btn_danger")
        else:
            self.user_name_lbl.setText("Não conectado")
            self.user_sub_lbl.setText("kovaaks.com")
            self.btn_login.setText("Fazer Login")
            self.btn_login.setObjectName("btn_primary")
        self.btn_login.style().unpolish(self.btn_login)
        self.btn_login.style().polish(self.btn_login)

    # ── Online search ─────────────────────────────────────────

    def _do_online_search(self):
        q = self.online_search_input.text().strip()
        self._online_page = 0
        self._online_results = []
        self._clear_results_layout(self.online_results_layout)
        self.btn_load_more.hide()
        self._run_online_search(q, page=0)

    def _load_more_online(self):
        self._online_page += 1
        q = self.online_search_input.text().strip()
        self._run_online_search(q, page=self._online_page)

    def _run_online_search(self, q: str, page: int):
        if not self.client.is_logged_in():
            self._show_online_message("⚠ Faça login para buscar playlists online.")
            return
        self._show_online_message("Buscando…")
        self._search_worker = SearchPlaylistsWorker(self.client, q, page)
        self._search_worker.success.connect(self._on_online_results)
        self._search_worker.error.connect(self._on_online_error)
        self._search_worker.start()

    def _on_online_results(self, data: dict):
        items = data.get("data", data.get("playlists", data.get("items", [])))
        if self._online_page == 0:
            self._clear_results_layout(self.online_results_layout)
        if not items:
            if self._online_page == 0:
                self._show_online_message("Nenhuma playlist encontrada.")
            self.btn_load_more.hide()
            return

        for item in items:
            card = PlaylistCard(item)
            card.clicked.connect(self._on_online_playlist_clicked)
            self.online_results_layout.insertWidget(
                self.online_results_layout.count() - 1, card
            )
            self._online_results.append(item)

        total = data.get("total", 0)
        if total and len(self._online_results) < int(total):
            self.btn_load_more.show()
        else:
            self.btn_load_more.hide()
        self._set_status(f"✓ {len(self._online_results)} playlists carregadas")

    def _on_online_error(self, msg: str):
        self._show_online_message(f"❌ Erro: {msg}")

    def _on_online_playlist_clicked(self, data: dict):
        playlist_id = data.get("playlistId", data.get("id", ""))
        if not playlist_id:
            self._import_playlist_from_data(data)
            return
        self._set_status("Carregando detalhes…")
        self._detail_worker = GetPlaylistDetailWorker(self.client, str(playlist_id))
        self._detail_worker.success.connect(self._on_detail_loaded)
        self._detail_worker.error.connect(lambda e: self._set_status(f"Erro: {e}"))
        self._detail_worker.start()

    def _on_detail_loaded(self, data: dict):
        self._import_playlist_from_data(data)

    def _import_playlist_from_data(self, data: dict):
        playlist = self.playlist_manager.import_from_api_data(data)
        if not self.playlist_manager.playlists_dir:
            QMessageBox.warning(
                self, "Pasta não configurada",
                "Configure a pasta de playlists do KovaaKs em Configurações primeiro."
            )
            return
        reply = QMessageBox.question(
            self, "Importar Playlist",
            f"Importar '{playlist.name}' com {playlist.scenario_count} cenários para o KovaaKs?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                path = self.playlist_manager.save_playlist(playlist)
                self._set_status(f"✓ Playlist '{playlist.name}' importada! Reinicie o KovaaKs.")
                QMessageBox.information(
                    self, "Importado!",
                    f"Playlist salva em:\n{path}\n\nReinicie o KovaaKs para ver nas playlists locais."
                )
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha ao salvar: {e}")

    # ── Local playlists ───────────────────────────────────────

    def _load_local_playlists(self):
        path = self.playlist_manager.playlists_dir
        if path:
            self.local_path_lbl.setText(str(path))
        else:
            self.local_path_lbl.setText("⚠ Pasta não configurada — veja Configurações")
        self.local_playlists = self.playlist_manager.load_local_playlists()
        self._refresh_local_cards()

    def _refresh_local_cards(self):
        self._clear_results_layout(self.local_results_layout)
        if not self.local_playlists:
            lbl = QLabel("Nenhuma playlist local encontrada." if self.playlist_manager.playlists_dir
                         else "Configure a pasta do KovaaKs em Configurações.")
            lbl.setObjectName("card_meta")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.local_results_layout.insertWidget(0, lbl)
            return
        for pl in self.local_playlists:
            card = LocalPlaylistCard(pl)
            card.edit_requested.connect(self._edit_playlist)
            card.delete_requested.connect(self._delete_playlist)
            self.local_results_layout.insertWidget(
                self.local_results_layout.count() - 1, card
            )

    def _create_playlist(self):
        dlg = PlaylistEditorDialog(self.client, None, self)
        dlg.playlist_saved.connect(self._save_and_reload)
        dlg.exec()

    def _edit_playlist(self, playlist: Playlist):
        dlg = PlaylistEditorDialog(self.client, playlist, self)
        dlg.playlist_saved.connect(self._save_and_reload)
        dlg.exec()

    def _save_and_reload(self, playlist: Playlist):
        if not self.playlist_manager.playlists_dir:
            QMessageBox.warning(self, "Pasta não configurada",
                                "Configure a pasta do KovaaKs primeiro.")
            return
        try:
            self.playlist_manager.save_playlist(playlist)
            self._load_local_playlists()
            self._set_status(f"✓ Playlist '{playlist.name}' salva!")
        except Exception as e:
            QMessageBox.critical(self, "Erro ao salvar", str(e))

    def _delete_playlist(self, playlist: Playlist):
        reply = QMessageBox.question(
            self, "Excluir Playlist",
            f"Excluir '{playlist.name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.playlist_manager.delete_playlist(playlist)
            self._load_local_playlists()
            self._set_status(f"🗑 Playlist '{playlist.name}' excluída.")

    # ── Settings ──────────────────────────────────────────────

    def _browse_dir(self):
        path = QFileDialog.getExistingDirectory(self, "Selecionar pasta de Playlists do KovaaKs")
        if path:
            self.playlist_manager.playlists_dir = Path(path)
            self.dir_input.setText(path)
            self._set_status("✓ Pasta configurada manualmente.")

    def _auto_detect(self):
        path = KovaaksPathFinder.find_playlists_dir()
        if path:
            self.playlist_manager.playlists_dir = path
            self.dir_input.setText(str(path))
            self._set_status(f"✓ KovaaKs detectado: {path}")
        else:
            QMessageBox.warning(self, "Não encontrado",
                                "KovaaKs não foi detectado automaticamente. Escolha a pasta manualmente.")

    # ── Helpers ───────────────────────────────────────────────

    def _clear_results_layout(self, layout):
        while layout.count() > 1:
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _show_online_message(self, text: str):
        self._clear_results_layout(self.online_results_layout)
        lbl = QLabel(text)
        lbl.setObjectName("card_meta")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.online_results_layout.insertWidget(0, lbl)

    def _set_status(self, msg: str, duration: int = 4000):
        self.status_lbl.setText(msg)
        self._status_timer.start(duration)

    def _clear_status(self):
        self.status_lbl.setText("Pronto")
