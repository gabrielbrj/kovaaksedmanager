"""Login dialog for KovaaKs account"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QApplication
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from core.workers import LoginWorker
from api.client import KovaaksClient


class LoginDialog(QDialog):
    login_success = pyqtSignal(dict)

    def __init__(self, client: KovaaksClient, parent=None):
        super().__init__(parent)
        self.client = client
        self.worker = None
        self.setWindowTitle("Login – KovaaKs")
        self.setModal(True)
        self.setFixedSize(400, 360)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 36, 36, 36)
        layout.setSpacing(0)

        # Header
        title = QLabel("🎯 Entrar na conta")
        title.setObjectName("panel_title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        sub = QLabel("kovaaks.com")
        sub.setObjectName("panel_subtitle")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)
        layout.addSpacing(28)

        # Email
        lbl_email = QLabel("Email")
        lbl_email.setObjectName("card_meta")
        layout.addWidget(lbl_email)
        layout.addSpacing(4)
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("seu@email.com")
        layout.addWidget(self.email_input)
        layout.addSpacing(14)

        # Password
        lbl_pw = QLabel("Senha")
        lbl_pw.setObjectName("card_meta")
        layout.addWidget(lbl_pw)
        layout.addSpacing(4)
        self.pw_input = QLineEdit()
        self.pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw_input.setPlaceholderText("••••••••")
        self.pw_input.returnPressed.connect(self._do_login)
        layout.addWidget(self.pw_input)
        layout.addSpacing(20)

        # Error label
        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #f87171; font-size: 12px;")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        # Buttons
        btn_row = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        self.btn_login = QPushButton("Entrar")
        self.btn_login.setObjectName("btn_primary")
        self.btn_login.clicked.connect(self._do_login)
        btn_row.addWidget(self.btn_login)
        layout.addLayout(btn_row)

    def _do_login(self):
        email = self.email_input.text().strip()
        password = self.pw_input.text()
        if not email or not password:
            self._show_error("Preencha email e senha.")
            return
        self.btn_login.setEnabled(False)
        self.btn_login.setText("Entrando...")
        self.error_label.hide()

        self.worker = LoginWorker(self.client, email, password)
        self.worker.success.connect(self._on_success)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_success(self, data: dict):
        self.btn_login.setEnabled(True)
        self.btn_login.setText("Entrar")
        self.login_success.emit(data)
        self.accept()

    def _on_error(self, msg: str):
        self.btn_login.setEnabled(True)
        self.btn_login.setText("Entrar")
        self._show_error(msg)

    def _show_error(self, msg: str):
        self.error_label.setText(msg)
        self.error_label.show()
