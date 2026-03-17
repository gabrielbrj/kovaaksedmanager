"""
KovaaKs Playlist Manager - Main Window (PyQt6)
"""
import sys, os, json
from typing import Optional, List, Dict
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import (
    KovaaksAPI, KovaaksAPIError,
    find_or_create_playlist_dir, load_local_playlists,
    save_playlist, delete_playlist, create_empty_playlist,
    build_playlist_from_api, sanitize_filename, auto_detect_kovaaks_playlist_dir
)

C = {
    "bg":"#0D0F14","bg2":"#131720","bg3":"#1A1F2E","border":"#252C3F",
    "accent":"#FF6B2B","accent_dim":"#C4501E","accent_glow":"rgba(255,107,43,0.15)",
    "text":"#E8ECF4","text_dim":"#7A8299","text_muted":"#404660",
    "success":"#2ECC71","error":"#E74C3C","warning":"#F39C12",
    "card":"#161B27","card_hover":"#1E2538",
}

STYLE = f"""
QMainWindow,QWidget{{background:{C['bg']};color:{C['text']};font-family:'Segoe UI','Consolas',monospace;font-size:13px;}}
QFrame#sidebar{{background:{C['bg2']};border-right:1px solid {C['border']};}}
QPushButton{{background:{C['bg3']};color:{C['text']};border:1px solid {C['border']};border-radius:6px;padding:8px 16px;font-size:13px;}}
QPushButton:hover{{background:{C['card_hover']};border-color:{C['accent']};color:{C['accent']};}}
QPushButton:pressed{{background:{C['accent_dim']};color:white;}}
QPushButton#accent_btn{{background:{C['accent']};color:white;border:none;font-weight:bold;}}
QPushButton#accent_btn:hover{{background:#FF8C50;border:none;}}
QPushButton#sidebar_btn{{background:transparent;border:none;border-radius:8px;color:{C['text_dim']};text-align:left;padding:10px 16px;font-size:13px;}}
QPushButton#sidebar_btn:hover{{background:{C['bg3']};color:{C['text']};}}
QPushButton#sidebar_btn[active="true"]{{background:{C['bg3']};color:{C['accent']};border-left:3px solid {C['accent']};}}
QPushButton#danger_btn{{background:transparent;border:1px solid {C['error']};color:{C['error']};border-radius:6px;padding:6px 12px;}}
QPushButton#danger_btn:hover{{background:{C['error']};color:white;}}
QPushButton#icon_btn{{background:transparent;border:none;color:{C['text_dim']};padding:4px;border-radius:4px;font-size:15px;}}
QPushButton#icon_btn:hover{{color:{C['accent']};background:{C['bg3']};}}
QLineEdit{{background:{C['bg3']};border:1px solid {C['border']};border-radius:6px;padding:8px 12px;color:{C['text']};font-size:13px;selection-background-color:{C['accent']};}}
QLineEdit:focus{{border-color:{C['accent']};}}
QListWidget{{background:{C['bg2']};border:1px solid {C['border']};border-radius:8px;outline:none;padding:4px;}}
QListWidget::item{{padding:10px 12px;border-radius:6px;margin:2px 0;color:{C['text']};}}
QListWidget::item:hover{{background:{C['card_hover']};}}
QListWidget::item:selected{{background:{C['bg3']};color:{C['accent']};border:1px solid {C['border']};}}
QTextEdit{{background:{C['bg3']};border:1px solid {C['border']};border-radius:6px;padding:8px;color:{C['text']};font-family:'Consolas',monospace;font-size:12px;}}
QTextEdit:focus{{border-color:{C['accent']};}}
QLabel#title{{font-size:22px;font-weight:bold;color:{C['text']};}}
QLabel#subtitle{{font-size:12px;color:{C['text_dim']};}}
QLabel#section{{font-size:11px;font-weight:bold;color:{C['text_muted']};letter-spacing:1.5px;}}
QLabel#badge_neutral{{background:{C['bg3']};color:{C['text_dim']};border-radius:10px;padding:2px 8px;font-size:11px;border:1px solid {C['border']};}}
QFrame#card{{background:{C['card']};border:1px solid {C['border']};border-radius:10px;}}
QFrame#divider{{background:{C['border']};max-height:1px;min-height:1px;}}
QStatusBar{{background:{C['bg2']};color:{C['text_dim']};border-top:1px solid {C['border']};font-size:11px;}}
QScrollBar:vertical{{background:{C['bg2']};width:8px;border-radius:4px;}}
QScrollBar::handle:vertical{{background:{C['border']};border-radius:4px;min-height:20px;}}
QScrollBar::handle:vertical:hover{{background:{C['accent']};}}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{{height:0px;}}
QProgressBar{{background:{C['bg3']};border:none;border-radius:3px;height:4px;}}
QProgressBar::chunk{{background:{C['accent']};border-radius:3px;}}
QDialog{{background:{C['bg']};}}
QSplitter::handle{{background:{C['border']};width:1px;}}
"""

class Divider(QFrame):
    def __init__(self):
        super().__init__(); self.setObjectName("divider"); self.setFrameShape(QFrame.Shape.HLine)

class SectionLabel(QLabel):
    def __init__(self, t): super().__init__(t.upper()); self.setObjectName("section")

# ── Workers ──────────────────────────────────────────────────────────────────
class SearchWorker(QThread):
    results = pyqtSignal(object); error = pyqtSignal(str)
    def __init__(self, api, query, page=0):
        super().__init__(); self.api=api; self.query=query; self.page=page
    def run(self):
        try: self.results.emit(self.api.search_playlists(self.query, self.page))
        except Exception as e: self.error.emit(str(e))

class LoginWorker(QThread):
    success = pyqtSignal(dict); error = pyqtSignal(str)
    def __init__(self, api, email, password):
        super().__init__(); self.api=api; self.email=email; self.password=password
    def run(self):
        try: self.success.emit(self.api.login(self.email, self.password))
        except Exception as e: self.error.emit(str(e))

# ── Painel de Busca ──────────────────────────────────────────────────────────
class SearchPanel(QWidget):
    playlist_selected = pyqtSignal(dict)
    def __init__(self, api):
        super().__init__(); self.api=api; self.page=0; self._build()
    def _build(self):
        L = QVBoxLayout(self); L.setContentsMargins(24,20,24,20); L.setSpacing(14)
        h = QHBoxLayout()
        t = QLabel("Buscar Playlists"); t.setObjectName("title")
        h.addWidget(t); L.addLayout(h)
        s = QLabel("Encontre playlists na plataforma KovaaKs e importe para o editor"); s.setObjectName("subtitle")
        L.addWidget(s); L.addWidget(Divider())
        sr = QHBoxLayout()
        self.search_input = QLineEdit(); self.search_input.setPlaceholderText("Buscar por nome, jogo..."); self.search_input.setFixedHeight(42)
        self.search_input.returnPressed.connect(self._search)
        sb = QPushButton("Buscar"); sb.setObjectName("accent_btn"); sb.setFixedSize(90,42); sb.clicked.connect(self._search)
        self.search_btn = sb; sr.addWidget(self.search_input); sr.addWidget(sb); L.addLayout(sr)
        self.progress = QProgressBar(); self.progress.setRange(0,0); self.progress.setFixedHeight(3); self.progress.hide(); L.addWidget(self.progress)
        self.status_lbl = QLabel("Digite para buscar playlists online..."); self.status_lbl.setStyleSheet(f"color:{C['text_dim']};font-size:12px;"); L.addWidget(self.status_lbl)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.results_container = QWidget(); self.results_layout = QVBoxLayout(self.results_container); self.results_layout.setSpacing(8); self.results_layout.addStretch()
        scroll.setWidget(self.results_container); L.addWidget(scroll,1)
        pr = QHBoxLayout()
        self.prev_btn = QPushButton("← Anterior"); self.prev_btn.clicked.connect(lambda: self._search(self.page-1)); self.prev_btn.hide()
        self.next_btn = QPushButton("Próximo →"); self.next_btn.clicked.connect(lambda: self._search(self.page+1)); self.next_btn.hide()
        self.page_lbl = QLabel(""); self.page_lbl.setStyleSheet(f"color:{C['text_dim']};"); self.page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pr.addWidget(self.prev_btn); pr.addStretch(); pr.addWidget(self.page_lbl); pr.addStretch(); pr.addWidget(self.next_btn); L.addLayout(pr)
    def _search(self, page=0):
        self.page = page; self.search_btn.setEnabled(False); self.progress.show(); self.status_lbl.setText("Buscando..."); self._clear()
        self.worker = SearchWorker(self.api, self.search_input.text().strip(), page)
        self.worker.results.connect(self._on_results); self.worker.error.connect(self._on_error); self.worker.start()
    def _on_results(self, data):
        self.progress.hide(); self.search_btn.setEnabled(True)
        if isinstance(data, list):
            playlists = data
        else:
            playlists = data.get("playlists") or data.get("data") or data.get("results") or []
        total = data.get("total", len(playlists)) if isinstance(data, dict) else len(playlists)
        self._clear()
        if not playlists: self.status_lbl.setText("Nenhuma playlist encontrada."); return
        self.status_lbl.setText(f"{total} playlists — página {self.page+1}")
        for p in playlists:
            card = self._make_card(p); self.results_layout.insertWidget(self.results_layout.count()-1, card)
        has_more = (self.page+1)*20 < int(total)
        self.prev_btn.setVisible(self.page > 0); self.next_btn.setVisible(has_more)
        self.page_lbl.setText(f"Pág. {self.page+1}" if (self.page>0 or has_more) else "")
    def _on_error(self, msg):
        self.progress.hide(); self.search_btn.setEnabled(True); self.status_lbl.setText(f"⚠ {msg}")
    def _clear(self):
        while self.results_layout.count() > 1:
            item = self.results_layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
    def _make_card(self, data):
        card = QFrame(); card.setObjectName("card"); card.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        L = QVBoxLayout(card); L.setContentsMargins(14,12,14,12); L.setSpacing(6)
        name = data.get("playlistName") or data.get("name","Sem nome")
        # scenarioList é o campo real da API; scenarios é o campo local
        scenario_count = len(data.get("scenarioList") or data.get("scenarios") or [])
        r1 = QHBoxLayout()
        nl = QLabel(name); nl.setFont(QFont("Segoe UI",13,QFont.Weight.Bold)); nl.setStyleSheet(f"color:{C['text']};")
        bl = QLabel(f"{scenario_count} cenários"); bl.setObjectName("badge_neutral")
        r1.addWidget(nl); r1.addStretch()
        # Subscribers (só vem da API online)
        subs = data.get("subscribers")
        if subs:
            sl = QLabel(f"👥 {subs:,}"); sl.setStyleSheet(f"color:{C['text_dim']};font-size:11px;"); r1.addWidget(sl)
        r1.addWidget(bl); L.addLayout(r1)
        desc = data.get("description","")
        if desc:
            dl = QLabel(desc[:110]+("..." if len(desc)>110 else "")); dl.setStyleSheet(f"color:{C['text_dim']};font-size:12px;"); dl.setWordWrap(True); L.addWidget(dl)
        # Tags: usa aimType da API se não tiver tags
        tags = data.get("tags") or []
        aim = data.get("aimType","")
        if not tags and aim:
            tags = [t.strip() for t in aim.split(",") if t.strip()]
        if tags:
            tr = QHBoxLayout()
            for tag in tags[:5]:
                tl = QLabel(str(tag)); tl.setStyleSheet(f"color:{C['accent']};font-size:11px;background:{C['accent_glow']};border-radius:4px;padding:2px 6px;"); tr.addWidget(tl)
            tr.addStretch(); L.addLayout(tr)
        card.mousePressEvent = lambda e, d=data: self.playlist_selected.emit(d) if e.button()==Qt.MouseButton.LeftButton else None
        return card

# ── Editor de Playlist ────────────────────────────────────────────────────────
class EditorPanel(QWidget):
    playlist_saved = pyqtSignal(str)

    def __init__(self, get_dir):
        super().__init__()
        self.get_dir = get_dir
        self.playlist = None
        self.filepath = None
        self._build()

    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ══ COLUNA ESQUERDA — playlists salvas ══════════════════════════════
        left_panel = QFrame()
        left_panel.setFixedWidth(240)
        left_panel.setStyleSheet(f"QFrame{{background:{C['bg2']};border-right:1px solid {C['border']};}}")
        lp = QVBoxLayout(left_panel)
        lp.setContentsMargins(14, 16, 14, 14)
        lp.setSpacing(8)

        lp_title = QLabel("MINHAS PLAYLISTS")
        lp_title.setStyleSheet(f"color:{C['text_muted']};font-size:10px;font-weight:bold;letter-spacing:1.5px;")
        lp.addWidget(lp_title)

        new_btn = QPushButton("＋  Nova Playlist")
        new_btn.setObjectName("accent_btn")
        new_btn.setFixedHeight(34)
        new_btn.clicked.connect(self._new)
        lp.addWidget(new_btn)

        self.saved_list = QListWidget()
        self.saved_list.setStyleSheet(f"""
            QListWidget{{background:transparent;border:none;outline:none;}}
            QListWidget::item{{padding:10px 8px;border-radius:6px;color:{C['text_dim']};font-size:12px;}}
            QListWidget::item:hover{{background:{C['bg3']};color:{C['text']};}}
            QListWidget::item:selected{{background:{C['bg3']};color:{C['accent']};}}
        """)
        self.saved_list.itemClicked.connect(self._load_saved)
        lp.addWidget(self.saved_list, 1)

        refresh_btn = QPushButton("↻  Atualizar")
        refresh_btn.setFixedHeight(30)
        refresh_btn.clicked.connect(self._refresh_saved)
        lp.addWidget(refresh_btn)

        root.addWidget(left_panel)

        # ══ ÁREA CENTRAL — editor ════════════════════════════════════════════
        center = QWidget()
        center.setStyleSheet(f"background:{C['bg']};")
        cl = QVBoxLayout(center)
        cl.setContentsMargins(24, 20, 24, 16)
        cl.setSpacing(14)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("Editor de Playlist")
        title.setStyleSheet(f"color:{C['text']};font-size:20px;font-weight:bold;")
        self.current_lbl = QLabel("Nova playlist")
        self.current_lbl.setStyleSheet(f"color:{C['text_muted']};font-size:11px;font-family:Consolas;")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.current_lbl)
        cl.addLayout(hdr)

        div = QFrame(); div.setObjectName("divider"); div.setFrameShape(QFrame.Shape.HLine)
        cl.addWidget(div)

        # Splitter: info | cenários
        sp = QSplitter(Qt.Orientation.Horizontal)
        sp.setChildrenCollapsible(False)
        sp.setStyleSheet("QSplitter::handle{background:#252C3F;width:1px;}")

        # Info
        info_frame = QFrame()
        info_frame.setStyleSheet(f"QFrame{{background:{C['card']};border:1px solid {C['border']};border-radius:10px;}}")
        il = QVBoxLayout(info_frame)
        il.setContentsMargins(18, 16, 18, 16)
        il.setSpacing(10)

        il.addWidget(self._lbl("DADOS DA PLAYLIST", muted=True, small=True))

        il.addWidget(self._lbl("Nome *"))
        self.name_inp = QLineEdit()
        self.name_inp.setPlaceholderText("Nome da playlist")
        self.name_inp.setFixedHeight(38)
        il.addWidget(self.name_inp)

        il.addWidget(self._lbl("Descrição"))
        self.desc_inp = QTextEdit()
        self.desc_inp.setPlaceholderText("Descrição (opcional)")
        self.desc_inp.setFixedHeight(72)
        il.addWidget(self.desc_inp)

        il.addWidget(self._lbl("Tags"))
        self.tags_inp = QLineEdit()
        self.tags_inp.setPlaceholderText("Separadas por vírgula")
        self.tags_inp.setFixedHeight(36)
        il.addWidget(self.tags_inp)

        il.addStretch()

        save_btn = QPushButton("💾   Salvar no KovaaKs")
        save_btn.setObjectName("accent_btn")
        save_btn.setFixedHeight(40)
        save_btn.clicked.connect(self._save)
        il.addWidget(save_btn)

        json_btn = QPushButton("{ }   Ver JSON")
        json_btn.setFixedHeight(34)
        json_btn.clicked.connect(self._show_json)
        il.addWidget(json_btn)

        # Cenários
        scen_frame = QFrame()
        scen_frame.setStyleSheet(f"QFrame{{background:{C['card']};border:1px solid {C['border']};border-radius:10px;}}")
        rl = QVBoxLayout(scen_frame)
        rl.setContentsMargins(18, 16, 18, 16)
        rl.setSpacing(10)

        sh = QHBoxLayout()
        scen_title = QLabel("CENÁRIOS")
        scen_title.setStyleSheet(f"color:{C['text_muted']};font-size:10px;font-weight:bold;letter-spacing:1.5px;")
        self.scen_count = QLabel("0 cenários")
        self.scen_count.setStyleSheet(f"color:{C['text_dim']};font-size:12px;")
        add_btn = QPushButton("＋ Adicionar")
        add_btn.setFixedHeight(30)
        add_btn.setStyleSheet(f"QPushButton{{background:{C['bg3']};border:1px solid {C['border']};border-radius:5px;color:{C['text']};padding:2px 10px;font-size:12px;}}QPushButton:hover{{border-color:{C['accent']};color:{C['accent']};}}")
        add_btn.clicked.connect(self._add_scenario)
        sh.addWidget(scen_title)
        sh.addWidget(self.scen_count)
        sh.addStretch()
        sh.addWidget(add_btn)
        rl.addLayout(sh)

        self.scen_filter = QLineEdit()
        self.scen_filter.setPlaceholderText("🔍  Filtrar cenários...")
        self.scen_filter.setFixedHeight(32)
        self.scen_filter.textChanged.connect(self._filter)
        rl.addWidget(self.scen_filter)

        self.scen_list = QListWidget()
        self.scen_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.scen_list.setStyleSheet(f"""
            QListWidget{{background:{C['bg3']};border:1px solid {C['border']};border-radius:6px;outline:none;padding:4px;}}
            QListWidget::item{{padding:0px;border-radius:4px;}}
            QListWidget::item:selected{{background:{C['card_hover']};}}
            QListWidget::item:hover{{background:{C['card_hover']};}}
        """)
        rl.addWidget(self.scen_list, 1)

        hint = QLabel("💡 Arraste para reordenar • ✕ para remover")
        hint.setStyleSheet(f"color:{C['text_muted']};font-size:10px;")
        rl.addWidget(hint)

        sp.addWidget(info_frame)
        sp.addWidget(scen_frame)
        sp.setSizes([320, 500])
        cl.addWidget(sp, 1)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet(f"color:{C['text_dim']};font-size:11px;")
        cl.addWidget(self.status_lbl)

        root.addWidget(center, 1)

        # Init
        self._load(create_empty_playlist("Minha Playlist"))
        self._refresh_saved()

    def _lbl(self, text, muted=False, small=False):
        l = QLabel(text)
        color = C['text_muted'] if muted else C['text_dim']
        size = "10px" if small else "12px"
        weight = "bold" if small else "normal"
        l.setStyleSheet(f"color:{color};font-size:{size};font-weight:{weight};letter-spacing:{'1.5px' if small else '0'};")
        return l

    def _refresh_saved(self):
        self.saved_list.clear()
        pdir = self.get_dir()
        if not pdir:
            self.saved_list.addItem("  Pasta não configurada")
            return
        playlists = load_local_playlists(pdir)
        self._saved_playlists = playlists
        for p in playlists:
            name = p.get("playlistName") or p.get("name") or p.get("_filename", "?")
            count = len(p.get("scenarios", []))
            item = QListWidgetItem(f"  {name}\n  {count} cenários")
            item.setSizeHint(QSize(0, 48))
            self.saved_list.addItem(item)

    def _load_saved(self, item):
        row = self.saved_list.row(item)
        if hasattr(self, "_saved_playlists") and 0 <= row < len(self._saved_playlists):
            p = self._saved_playlists[row]
            self._load(p, p.get("_filepath"))

    def _load(self, data, filepath=None):
        self.playlist = data
        self.filepath = filepath
        self.name_inp.setText(data.get("playlistName") or data.get("name", ""))
        self.desc_inp.setPlainText(data.get("description", ""))
        self.tags_inp.setText(", ".join(str(t) for t in data.get("tags", [])))
        fname = os.path.basename(filepath) if filepath else "nova playlist"
        self.current_lbl.setText(fname)
        self._refresh()

    def load_from_dict(self, data, filepath=None):
        self._load(data, filepath)

    def _refresh(self):
        self.scen_list.clear()
        scenarios = (self.playlist or {}).get("scenarios", [])
        self.scen_count.setText(f"{len(scenarios)} cenários")
        for i, s in enumerate(scenarios):
            item = QListWidgetItem()
            w = QWidget()
            w.setStyleSheet(f"background:transparent;")
            wl = QHBoxLayout(w)
            wl.setContentsMargins(8, 4, 8, 4)

            num = QLabel(f"#{i+1:02d}")
            num.setFixedWidth(32)
            num.setStyleSheet(f"color:{C['text_muted']};font-size:11px;font-family:Consolas;")

            name_lbl = QLabel(s.get("scenarioName", "?"))
            name_lbl.setStyleSheet(f"color:{C['text']};font-size:12px;")

            comp = s.get("completionsBeforeAdvancing", 1)
            comp_lbl = QLabel(f"×{comp}")
            comp_lbl.setStyleSheet(f"color:{C['accent']};font-size:11px;font-weight:bold;")
            comp_lbl.setFixedWidth(28)

            rm = QPushButton("✕")
            rm.setFixedSize(20, 20)
            rm.setStyleSheet(f"QPushButton{{background:transparent;border:none;color:{C['text_muted']};font-size:12px;border-radius:3px;}}QPushButton:hover{{color:{C['error']};background:{C['bg3']};}}")
            rm.clicked.connect(lambda _, idx=i: self._remove(idx))

            wl.addWidget(num)
            wl.addWidget(name_lbl, 1)
            wl.addWidget(comp_lbl)
            wl.addWidget(rm)

            item.setSizeHint(QSize(0, 34))
            self.scen_list.addItem(item)
            self.scen_list.setItemWidget(item, w)

    def _filter(self, text):
        scenarios = (self.playlist or {}).get("scenarios", [])
        for i in range(self.scen_list.count()):
            item = self.scen_list.item(i)
            name = scenarios[i].get("scenarioName", "") if i < len(scenarios) else ""
            item.setHidden(text.lower() not in name.lower())

    def _add_scenario(self):
        name, ok = QInputDialog.getText(self, "Adicionar Cenário", "Nome exato do cenário no KovaaKs:")
        if ok and name.strip():
            self.playlist.setdefault("scenarios", []).append({
                "scenarioName": name.strip(),
                "scenarioWeight": 1,
                "completionsBeforeAdvancing": 1,
            })
            self._refresh()

    def _remove(self, idx):
        if self.playlist and 0 <= idx < len(self.playlist.get("scenarios", [])):
            self.playlist["scenarios"].pop(idx)
            self._refresh()

    def _collect(self):
        if not self.playlist:
            self.playlist = {}
        self.playlist["playlistName"] = self.name_inp.text().strip()
        self.playlist["description"] = self.desc_inp.toPlainText().strip()
        raw = self.tags_inp.text().strip()
        self.playlist["tags"] = [t.strip() for t in raw.split(",") if t.strip()] if raw else []

    def _save(self):
        self._collect()
        if not (self.playlist or {}).get("playlistName", "").strip():
            self._setstatus("⚠ Dê um nome à playlist.", True)
            return
        pdir = self.get_dir()
        if not pdir:
            QMessageBox.warning(self, "Pasta não configurada", "Configure a pasta do KovaaKs nas configurações.")
            return
        try:
            fp = save_playlist(pdir, self.playlist, self.filepath)
            self.filepath = fp
            self.current_lbl.setText(os.path.basename(fp))
            self._setstatus(f"✓ Salvo: {os.path.basename(fp)}")
            self.playlist_saved.emit(fp)
            self._refresh_saved()
        except Exception as e:
            self._setstatus(f"✗ Erro: {e}", True)

    def _show_json(self):
        self._collect()
        dlg = QDialog(self)
        dlg.setWindowTitle("JSON da Playlist")
        dlg.resize(580, 500)
        dlg.setStyleSheet(STYLE)
        vl = QVBoxLayout(dlg)
        ed = QTextEdit()
        ed.setPlainText(json.dumps(
            {k: v for k, v in (self.playlist or {}).items() if not k.startswith("_")},
            indent=2, ensure_ascii=False
        ))
        vl.addWidget(ed)
        cb = QPushButton("Fechar")
        cb.clicked.connect(dlg.accept)
        vl.addWidget(cb)
        dlg.exec()

    def _new(self):
        if self.playlist and self.playlist.get("scenarios"):
            if QMessageBox.question(
                self, "Nova Playlist", "Descartar playlist atual?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            ) != QMessageBox.StandardButton.Yes:
                return
        self.filepath = None
        self._load(create_empty_playlist("Nova Playlist"))

    def _setstatus(self, msg, err=False):
        self.status_lbl.setStyleSheet(f"color:{C['error'] if err else C['success']};font-size:11px;")
        self.status_lbl.setText(msg)
        QTimer.singleShot(5000, lambda: self.status_lbl.setText(""))

# ── Minhas Playlists ──────────────────────────────────────────────────────────
class MyPanel(QWidget):
    open_in_editor = pyqtSignal(dict, str)
    def __init__(self, get_dir):
        super().__init__(); self.get_dir=get_dir; self.playlists=[]; self._build()
    def _build(self):
        L = QVBoxLayout(self); L.setContentsMargins(24,20,24,20); L.setSpacing(14)
        h = QHBoxLayout()
        t = QLabel("Minhas Playlists"); t.setObjectName("title")
        rb = QPushButton("↻ Atualizar"); rb.setFixedHeight(36); rb.clicked.connect(self.refresh)
        h.addWidget(t); h.addStretch(); h.addWidget(rb); L.addLayout(h)
        s = QLabel("Playlists salvas localmente na pasta do KovaaKs"); s.setObjectName("subtitle"); L.addWidget(s); L.addWidget(Divider())
        self.path_lbl = QLabel(""); self.path_lbl.setStyleSheet(f"color:{C['text_muted']};font-size:11px;font-family:Consolas;"); self.path_lbl.setWordWrap(True); L.addWidget(self.path_lbl)
        self.list_w = QListWidget(); self.list_w.itemDoubleClicked.connect(lambda _: self._edit()); L.addWidget(self.list_w,1)
        ar = QHBoxLayout()
        self.cnt = QLabel("0 playlists"); self.cnt.setStyleSheet(f"color:{C['text_dim']};font-size:12px;")
        eb = QPushButton("✏ Editar"); eb.clicked.connect(self._edit)
        db = QPushButton("Deletar"); db.setObjectName("danger_btn"); db.clicked.connect(self._delete)
        ar.addWidget(self.cnt); ar.addStretch(); ar.addWidget(eb); ar.addWidget(db); L.addLayout(ar)
        self.refresh()
    def refresh(self):
        pdir = self.get_dir(); self.path_lbl.setText(f"📁 {pdir or 'Pasta não configurada'}"); self.list_w.clear(); self.playlists = []
        if not pdir: self.cnt.setText("Pasta não configurada"); return
        self.playlists = load_local_playlists(pdir); self.cnt.setText(f"{len(self.playlists)} playlists")
        for p in self.playlists:
            name = p.get("playlistName") or p.get("name") or p.get("_filename","?")
            count = len(p.get("scenarios",[])); err = p.get("_error")
            item = QListWidgetItem(f"  {name}   ({count} cenários)" if not err else f"  ⚠ {name}")
            if err: item.setForeground(QColor(C["error"]))
            self.list_w.addItem(item)
    def _sel(self): r = self.list_w.currentRow(); return self.playlists[r] if 0<=r<len(self.playlists) else None
    def _edit(self):
        p = self._sel()
        if p: self.open_in_editor.emit(p, p.get("_filepath",""))
    def _delete(self):
        p = self._sel()
        if not p: return
        if QMessageBox.question(self,"Confirmar",f"Deletar '{p.get('playlistName','?')}'?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            if delete_playlist(p.get("_filepath","")): self.refresh()
            else: QMessageBox.warning(self,"Erro","Não foi possível deletar.")

# ── Configurações ─────────────────────────────────────────────────────────────
class SettingsPanel(QWidget):
    path_changed = pyqtSignal(str)
    def __init__(self, cur_path):
        super().__init__(); self.cur = cur_path; self._build()
    def _build(self):
        L = QVBoxLayout(self); L.setContentsMargins(24,20,24,20); L.setSpacing(16)
        t = QLabel("Configurações"); t.setObjectName("title"); L.addWidget(t); L.addWidget(Divider())
        card = QFrame(); card.setObjectName("card"); cl = QVBoxLayout(card); cl.setContentsMargins(20,20,20,20); cl.setSpacing(12)
        cl.addWidget(SectionLabel("Pasta do KovaaKs"))
        info = QLabel("O app detecta automaticamente a pasta via registro do Steam.\nSe não encontrar, configure manualmente abaixo.")
        info.setStyleSheet(f"color:{C['text_dim']};font-size:12px;"); info.setWordWrap(True); cl.addWidget(info)
        pr = QHBoxLayout()
        self.path_inp = QLineEdit(); self.path_inp.setPlaceholderText("Caminho da pasta Playlists..."); self.path_inp.setFixedHeight(38); self.path_inp.setText(self.cur or "")
        br = QPushButton("Procurar"); br.setFixedHeight(38); br.clicked.connect(self._browse)
        pr.addWidget(self.path_inp); pr.addWidget(br); cl.addLayout(pr)
        auto_b = QPushButton("🔍  Detectar Automaticamente"); auto_b.setFixedHeight(36); auto_b.clicked.connect(self._auto); cl.addWidget(auto_b)
        save_b = QPushButton("Aplicar"); save_b.setObjectName("accent_btn"); save_b.setFixedHeight(38); save_b.clicked.connect(self._apply); cl.addWidget(save_b)
        self.st = QLabel(""); self.st.setStyleSheet(f"color:{C['text_dim']};font-size:12px;"); cl.addWidget(self.st)
        L.addWidget(card)
        ab = QFrame(); ab.setObjectName("card"); al = QVBoxLayout(ab); al.setContentsMargins(20,16,20,16)
        al.addWidget(SectionLabel("Sobre"))
        abl = QLabel("<b>KovaaKs Playlist Manager</b><br>Versão 1.0 — Python + PyQt6<br><br>Busca, cria, edita e exporta playlists para o KovaaKs Aim Trainer.<br>Usa a API REST do site oficial kovaaks.com.")
        abl.setStyleSheet(f"color:{C['text_dim']};font-size:12px;"); abl.setWordWrap(True); al.addWidget(abl)
        L.addWidget(ab); L.addStretch()
    def _browse(self):
        p = QFileDialog.getExistingDirectory(self,"Pasta de playlists do KovaaKs")
        if p: self.path_inp.setText(p)
    def _auto(self):
        d = auto_detect_kovaaks_playlist_dir()
        if d: self.path_inp.setText(d); self._setstatus(f"✓ {d}",False)
        else: self._setstatus("Não encontrado. Configure manualmente.",True)
    def _apply(self):
        p = self.path_inp.text().strip()
        if p and not os.path.exists(p): self._setstatus("⚠ Caminho não existe.",True); return
        self.cur = p or None; self._setstatus("✓ Salvo!",False); self.path_changed.emit(p)
        QTimer.singleShot(3000, lambda: self.st.setText(""))
    def _setstatus(self,m,err): self.st.setStyleSheet(f"color:{C['error'] if err else C['success']};font-size:12px;"); self.st.setText(m)

# ── Login Panel ───────────────────────────────────────────────────────────────
class LoginWidget(QWidget):
    login_success = pyqtSignal(dict)
    def __init__(self, api):
        super().__init__(); self.api=api; self._build()
    def _build(self):
        outer = QVBoxLayout(self); outer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card = QFrame(); card.setObjectName("card"); card.setFixedWidth(380)
        L = QVBoxLayout(card); L.setContentsMargins(32,32,32,32); L.setSpacing(14)
        ttl = QLabel("⊕ KovaaKs"); ttl.setFont(QFont("Segoe UI",22,QFont.Weight.Bold)); ttl.setStyleSheet(f"color:{C['accent']};"); ttl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub = QLabel("Playlist Manager"); sub.setObjectName("subtitle"); sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        L.addWidget(ttl); L.addWidget(sub); L.addWidget(Divider())
        lbl = QLabel("Login com sua conta KovaaKs"); lbl.setStyleSheet(f"color:{C['text_dim']};font-size:12px;"); lbl.setAlignment(Qt.AlignmentFlag.AlignCenter); L.addWidget(lbl)
        self.email = QLineEdit(); self.email.setPlaceholderText("Email"); self.email.setFixedHeight(40)
        self.pwd = QLineEdit(); self.pwd.setPlaceholderText("Senha"); self.pwd.setEchoMode(QLineEdit.EchoMode.Password); self.pwd.setFixedHeight(40); self.pwd.returnPressed.connect(self._login)
        self.err = QLabel(""); self.err.setStyleSheet(f"color:{C['error']};font-size:12px;"); self.err.setAlignment(Qt.AlignmentFlag.AlignCenter); self.err.hide()
        self.prog = QProgressBar(); self.prog.setRange(0,0); self.prog.hide()
        self.btn = QPushButton("Entrar"); self.btn.setObjectName("accent_btn"); self.btn.setFixedHeight(42); self.btn.clicked.connect(self._login)
        skip = QPushButton("Continuar sem login"); skip.clicked.connect(lambda: self.login_success.emit({}))
        note = QLabel("Login necessário para buscar playlists online"); note.setStyleSheet(f"color:{C['text_muted']};font-size:11px;"); note.setAlignment(Qt.AlignmentFlag.AlignCenter); note.setWordWrap(True)
        for w in [self.email,self.pwd,self.err,self.prog,self.btn,skip,note]: L.addWidget(w)
        outer.addWidget(card)
    def _login(self):
        if not self.email.text().strip() or not self.pwd.text(): self.err.setText("Preencha email e senha."); self.err.show(); return
        self.btn.setEnabled(False); self.err.hide(); self.prog.show()
        self.w = LoginWorker(self.api, self.email.text().strip(), self.pwd.text())
        self.w.success.connect(lambda d: (self.prog.hide(), self.btn.setEnabled(True), self.login_success.emit(d)))
        self.w.error.connect(lambda m: (self.prog.hide(), self.btn.setEnabled(True), setattr(self,'_e',m), self.err.setText(m), self.err.show()))
        self.w.start()

# ── Main Window ───────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.api=KovaaksAPI(); self.pdir=None
        path,msg = find_or_create_playlist_dir(); self.pdir=path; self._startup=msg
        self.setWindowTitle("KovaaKs Playlist Manager"); self.setMinimumSize(1100,700); self.resize(1280,780); self.setStyleSheet(STYLE)
        self._build()
    def _get_dir(self): return self.pdir
    def _build(self):
        cw = QWidget(); self.setCentralWidget(cw)
        root = QHBoxLayout(cw); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        # Sidebar
        sb = QFrame(); sb.setObjectName("sidebar"); sb.setFixedWidth(210)
        sl = QVBoxLayout(sb); sl.setContentsMargins(12,20,12,16); sl.setSpacing(4)
        logo = QLabel("⊕ KovaaKs"); logo.setFont(QFont("Segoe UI",15,QFont.Weight.Bold)); logo.setStyleSheet(f"color:{C['accent']};padding:4px 8px 6px 8px;")
        lsub = QLabel("Playlist Manager"); lsub.setStyleSheet(f"color:{C['text_muted']};font-size:11px;padding:0 8px 12px 8px;")
        sl.addWidget(logo); sl.addWidget(lsub); sl.addWidget(Divider()); sl.addSpacing(8)
        self.nav_btns = []
        for lbl,idx in [("🔍  Buscar Online",0),("✏  Editor",1),("📂  Minhas Playlists",2),("⚙  Configurações",3)]:
            b = QPushButton(lbl); b.setObjectName("sidebar_btn"); b.setFixedHeight(40)
            b.clicked.connect(lambda _,i=idx: self._switch(i)); sl.addWidget(b); self.nav_btns.append(b)
        sl.addStretch(); sl.addWidget(Divider()); sl.addSpacing(6)
        self.user_lbl = QLabel("Não autenticado"); self.user_lbl.setStyleSheet(f"color:{C['text_muted']};font-size:11px;padding:4px 8px;"); self.user_lbl.setWordWrap(True)
        self.login_btn = QPushButton("🔑  Login"); self.login_btn.setObjectName("sidebar_btn"); self.login_btn.setFixedHeight(36); self.login_btn.clicked.connect(self._show_login)
        sl.addWidget(self.user_lbl); sl.addWidget(self.login_btn); root.addWidget(sb)
        # Stack
        self.stack = QStackedWidget()
        self.search_p = SearchPanel(self.api); self.stack.addWidget(self.search_p)
        self.editor_p = EditorPanel(self._get_dir); self.editor_p.playlist_saved.connect(self._saved); self.stack.addWidget(self.editor_p)
        self.my_p = MyPanel(self._get_dir); self.my_p.open_in_editor.connect(self._open_editor); self.stack.addWidget(self.my_p)
        self.set_p = SettingsPanel(self.pdir); self.set_p.path_changed.connect(self._path_changed); self.stack.addWidget(self.set_p)
        root.addWidget(self.stack,1)
        # Conecta importação de playlist
        self.search_p.playlist_selected.connect(self._on_playlist_click)
        self.statusBar().showMessage(self._startup)
        self._switch(0)
    def _switch(self, idx):
        self.stack.setCurrentIndex(idx)
        for i,b in enumerate(self.nav_btns):
            b.setProperty("active","true" if i==idx else "false"); b.style().unpolish(b); b.style().polish(b)
        if idx==2: self.my_p.refresh()
        if idx==1: self.editor_p._refresh_saved()  # atualiza lista lateral ao entrar no editor
    def _show_login(self):
        dlg = QDialog(self); dlg.setWindowTitle("Login"); dlg.resize(440,440); dlg.setStyleSheet(STYLE)
        vl = QVBoxLayout(dlg); lw = LoginWidget(self.api)
        def on_login(d):
            dlg.accept()
            if d:
                profile = d.get("profile") or {}
                uname = profile.get("webapp",{}).get("username") or profile.get("steamAccountName","Usuário")
                self.user_lbl.setText(f"✓ {uname}"); self.user_lbl.setStyleSheet(f"color:{C['success']};font-size:11px;padding:4px 8px;")
                self.login_btn.setText("Sair"); self.login_btn.clicked.disconnect(); self.login_btn.clicked.connect(self._logout)
                self.statusBar().showMessage(f"Logado como {uname}")
            else: self.statusBar().showMessage("Modo offline")
        lw.login_success.connect(on_login); vl.addWidget(lw); dlg.exec()
    def _logout(self):
        self.api.logout(); self.user_lbl.setText("Não autenticado"); self.user_lbl.setStyleSheet(f"color:{C['text_muted']};font-size:11px;padding:4px 8px;")
        self.login_btn.setText("🔑  Login"); self.login_btn.clicked.disconnect(); self.login_btn.clicked.connect(self._show_login); self.statusBar().showMessage("Deslogado")
    def _on_playlist_click(self, data):
        converted = build_playlist_from_api(data)
        n = converted.get("playlistName","?"); cnt = len(converted.get("scenarios",[]))
        if QMessageBox.question(self,"Importar Playlist",f"Importar '{n}' ({cnt} cenários) para o editor?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            self.editor_p.load_from_dict(converted); self._switch(1); self.statusBar().showMessage(f"'{n}' importada para o editor")
    def _open_editor(self, data, fp): self.editor_p.load_from_dict(data, fp); self._switch(1)
    def _saved(self, fp): self.statusBar().showMessage(f"✓ Salvo: {os.path.basename(fp)}"); self.my_p.refresh()
    def _path_changed(self, p): self.pdir = p or None; self.statusBar().showMessage(f"Pasta: {p or 'não configurada'}"); self.my_p.refresh()

def main():
    app = QApplication(sys.argv); app.setApplicationName("KovaaKs Playlist Manager")
    try:
        px = QPixmap(32,32); px.fill(QColor(C["accent"])); app.setWindowIcon(QIcon(px))
    except: pass
    w = MainWindow(); w.show(); sys.exit(app.exec())

if __name__ == "__main__": main()
