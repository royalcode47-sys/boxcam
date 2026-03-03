import os
import sys
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap
from database import Database


def resource_path(relative_path):
    """Obtiene la ruta absoluta al recurso, funciona para dev y para PyInstaller."""
    if hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.usuario_actual = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Login - BOXCAM")
        self.setFixedSize(450, 520)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
            }
            QLabel {
                color: #f8fafc;
                font-size: 14px;
            }
            QLineEdit {
                padding: 12px;
                border: 1px solid #334155;
                border-radius: 8px;
                background-color: #1e293b;
                color: #f8fafc;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 2px solid #38bdf8;
            }
            QPushButton {
                padding: 12px;
                background-color: #0284c7;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 15px;
                font-weight: bold;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #0ea5e9;
            }
            QPushButton:pressed {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(50, 40, 50, 40)

        # Logo
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        logo_path = resource_path("logo.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            pixmap = pixmap.scaled(200, 140, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_label.setPixmap(pixmap)
        else:
            logo_label.setText("🏢")
            logo_label.setStyleSheet("font-size: 64px; color: #38bdf8;")
        layout.addWidget(logo_label)

        # Título
        titulo = QLabel("Panel de Acceso")
        titulo.setAlignment(Qt.AlignCenter)
        titulo.setStyleSheet("font-size: 24px; font-weight: bold; color: #38bdf8; margin-bottom: 5px;")
        layout.addWidget(titulo)

        subtitulo = QLabel("Bienvenido al Sistema de Asistencia")
        subtitulo.setAlignment(Qt.AlignCenter)
        subtitulo.setStyleSheet("font-size: 13px; color: #94a3b8;")
        layout.addWidget(subtitulo)

        # Campos
        self.input_usuario = QLineEdit()
        self.input_usuario.setPlaceholderText("Usuario")
        layout.addWidget(self.input_usuario)

        self.input_password = QLineEdit()
        self.input_password.setPlaceholderText("Contraseña")
        self.input_password.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.input_password)

        # Botón
        btn_login = QPushButton("Iniciar Sesión")
        btn_login.setCursor(Qt.PointingHandCursor)
        btn_login.clicked.connect(self.login)
        layout.addWidget(btn_login)

        self.setLayout(layout)

        # Atajos
        self.input_password.returnPressed.connect(self.login)
        self.input_usuario.returnPressed.connect(self.login)

    def login(self):
        username = self.input_usuario.text().strip()
        password = self.input_password.text()

        if not username or not password:
            QMessageBox.warning(self, "Error", "Por favor ingrese usuario y contraseña")
            return

        # Verificar credenciales
        usuario = self.db.verificar_credenciales(username, password)

        if usuario:
            # Intentar registrar entrada (puede fallar si ya hay sesión activa hoy, lo cual está bien)
            self.db.registrar_entrada(usuario['id'])
            self.usuario_actual = usuario
            self.accept()
        else:
            QMessageBox.critical(self, "Error", "Usuario o contraseña incorrectos")
            self.input_password.clear()
            self.input_usuario.setFocus()