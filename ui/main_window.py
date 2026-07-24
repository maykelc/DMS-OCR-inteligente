import os
import sys
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QPushButton, 
                             QLabel, QHBoxLayout, QFileDialog, QInputDialog, 
                             QMessageBox, QSystemTrayIcon, QMenu, QApplication)
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from ui.template_editor import TemplateEditorWindow
from ui.rules_window import RulesWindow

from services.background_worker import MonitorWorker
from services.fuzzy_reprocessor import RepasadorInteligente
from core.rules_manager import get_available_templates, load_template_data
from utils.logger_config import logger

def resolver_ruta(ruta_relativa):
    """ Obtiene la ruta absoluta para los recursos, compatible con desarrollo y con PyInstaller .exe """
    if hasattr(sys, '_MEIPASS'):
        # Si se ejecuta desde el .exe, PyInstaller crea la variable _MEIPASS
        return os.path.join(sys._MEIPASS, ruta_relativa)
    # Si se ejecuta desde Python normal
    return os.path.join(os.path.abspath("."), ruta_relativa)


class RepasadorWorker(QThread):
    status_signal = pyqtSignal(str)

    def __init__(self, template_name: str, manual_folder: str):
        super().__init__()
        self.template_name = template_name
        self.manual_folder = manual_folder

    def run(self):
        try:
            self.status_signal.emit("♻️ Reprocesando documentos con Inteligencia Difusa... Por favor espera.")
            template_data = load_template_data(self.template_name)
            
            if not template_data:
                self.status_signal.emit("⚠️ Error: Plantilla no encontrada.")
                return

            repasador = RepasadorInteligente(template_data, self.manual_folder)
            repasador.procesar_rezagados()
            
            self.status_signal.emit("✅ Reprocesamiento difuso completado. Revisa tus carpetas de destino.")
        except Exception as e:
            logger.error(f"Error en RepasadorWorker: {str(e)}", exc_info=True)
            self.status_signal.emit("❌ Error crítico en el reprocesador.")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DMS Inteligente - Sistema de OCR Zonal Automatizado")
        self.resize(650, 500)
        self.worker = None 
        self.repasador_worker = None
        
        # 📌 1. Asignar tu imagen como icono de la ventana principal usando assets
        ruta_icono = resolver_ruta("assets/glulu.jpeg")
        self.setWindowIcon(QIcon(ruta_icono))
        
        self.init_ui()
        
        # 📌 2. Configurar la bandeja del sistema (System Tray)
        self.setup_system_tray()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)

        lbl_titulo = QLabel("Panel de Control - OCR & DMS")
        lbl_titulo.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl_titulo)

        self.btn_editor = QPushButton("🛠️ Crear / Editar Plantilla Zonal")
        self.btn_editor.setFont(QFont("Arial", 11))
        self.btn_editor.setMinimumHeight(50)
        self.btn_editor.clicked.connect(self.open_template_editor)
        layout.addWidget(self.btn_editor)

        self.btn_rules = QPushButton("📋 Configurar Nomenclatura y Reglas")
        self.btn_rules.setFont(QFont("Arial", 11))
        self.btn_rules.setMinimumHeight(50)
        self.btn_rules.clicked.connect(self.open_rules_config)
        layout.addWidget(self.btn_rules)

        self.btn_monitor = QPushButton("🚀 Iniciar Escaneo Automático en 2º Plano")
        self.btn_monitor.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.btn_monitor.setStyleSheet("background-color: #2ecc71; color: white;")
        self.btn_monitor.setMinimumHeight(60)
        self.btn_monitor.clicked.connect(self.toggle_monitoring)
        layout.addWidget(self.btn_monitor)

        self.btn_reprocess = QPushButton("♻️ Reprocesar Documentos Rezagados (Fuzzy Matching)")
        self.btn_reprocess.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.btn_reprocess.setStyleSheet("background-color: #f39c12; color: white;")
        self.btn_reprocess.setMinimumHeight(50)
        self.btn_reprocess.clicked.connect(self.start_reprocessing)
        layout.addWidget(self.btn_reprocess)

        layout.addStretch()

        self.lbl_status = QLabel("Estado: Sistema inactivo. Listo para configurar.")
        self.lbl_status.setStyleSheet("color: #34495e; font-weight: bold; padding: 10px; border: 1px solid #bdc3c7;")
        self.lbl_status.setWordWrap(True)
        layout.addWidget(self.lbl_status)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

    def setup_system_tray(self):
        """Inicializa el icono de la bandeja del sistema y su menú interactivo."""
        self.tray_icon = QSystemTrayIcon(self)
        
        # 📌 Cargamos la ruta del icono de forma dinámica para el System Tray
        ruta_icono = resolver_ruta("assets/glulu.jpeg")
        self.tray_icon.setIcon(QIcon(ruta_icono))

        # Crear menú contextual (clic derecho sobre el icono oculto)
        tray_menu = QMenu()
        
        action_show = tray_menu.addAction("📂 Abrir Panel de Control")
        action_show.triggered.connect(self.restore_from_tray)
        
        tray_menu.addSeparator()
        
        action_exit = tray_menu.addAction("❌ Cerrar Aplicación por Completo")
        action_exit.triggered.connect(self.exit_completely)
        
        self.tray_icon.setContextMenu(tray_menu)
        
        # Soporte para doble clic o clic normal para abrir la app directamente
        self.tray_icon.activated.connect(self.on_tray_icon_activated)
        self.tray_icon.show()

    def on_tray_icon_activated(self, reason):
        """Si hacen clic o doble clic en el icono de la barra, restauramos la app."""
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isHidden():
                self.restore_from_tray()
            else:
                self.hide()

    def changeEvent(self, event):
        """Detecta cuando el usuario minimiza la ventana principal."""
        if event.type() == event.Type.WindowStateChange:
            if self.isMinimized():
                # Ocultamos la ventana por completo (desaparece de la barra de tareas)
                self.hide()
                # Mostramos un globo de notificación avisando que sigue vivo
                self.tray_icon.showMessage(
                    "DMS OCR Inteligente",
                    "La aplicación se ha ocultado. Sigue escaneando en segundo plano.",
                    QSystemTrayIcon.MessageIcon.Information,
                    2000 # Duración en milisegundos
                )
                event.accept()
                return
        super().changeEvent(event)

    def restore_from_tray(self):
        """Trae la aplicación de vuelta al frente."""
        self.showNormal()
        self.activateWindow()

    def exit_completely(self):
        """Cierra de forma segura el watcher y finaliza el proceso."""
        if self.worker:
            self.worker.stop()
        self.tray_icon.hide()
        QApplication.instance().quit()

    # --- Lógica de botones ---
    def open_template_editor(self):
        self.editor_window = TemplateEditorWindow()
        self.editor_window.show()

    def open_rules_config(self):
        self.rules_window = RulesWindow()
        self.rules_window.show()

    def toggle_monitoring(self):
        if self.worker and self.worker.is_running:
            self.stop_monitoring()
        else:
            self.start_monitoring()

    def start_monitoring(self):
        templates = get_available_templates()
        if not templates:
            QMessageBox.warning(self, "Aviso", "No hay plantillas creadas. Ve al paso 1 primero.")
            return

        template_name, ok = QInputDialog.getItem(
            self, "Seleccionar Plantilla", 
            "¿Qué plantilla y reglas aplicaremos?", 
            templates, 0, False
        )
        if not ok or not template_name: return

        input_folder = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta de Escáner (Ingreso)")
        if not input_folder: return

        self.worker = MonitorWorker(template_name, input_folder)
        self.worker.status_signal.connect(self.update_status)
        self.worker.start()

        self.btn_monitor.setText("🛑 Detener Escaneo Automático")
        self.btn_monitor.setStyleSheet("background-color: #e74c3c; color: white;")
        self.btn_editor.setEnabled(False)
        self.btn_rules.setEnabled(False)
        self.btn_reprocess.setEnabled(False)

    def stop_monitoring(self):
        if self.worker:
            self.worker.stop()
            self.worker = None
        
        self.btn_monitor.setText("🚀 Iniciar Escaneo Automático en 2º Plano")
        self.btn_monitor.setStyleSheet("background-color: #2ecc71; color: white;")
        self.btn_editor.setEnabled(True)
        self.btn_rules.setEnabled(True)
        self.btn_reprocess.setEnabled(True)
        self.update_status("Monitoreo detenido. Sistema en reposo.")

    def start_reprocessing(self):
        templates = get_available_templates()
        if not templates:
            QMessageBox.warning(self, "Aviso", "No hay plantillas creadas para comparar.")
            return

        template_name, ok = QInputDialog.getItem(
            self, "Seleccionar Plantilla de Reglas", 
            "Selecciona el modelo para buscar clientes:", 
            templates, 0, False
        )
        if not ok or not template_name: return

        manual_folder = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta de 'Revisión_Manual'")
        if not manual_folder: return

        self.btn_reprocess.setEnabled(False)
        self.btn_monitor.setEnabled(False)

        self.repasador_worker = RepasadorWorker(template_name, manual_folder)
        self.repasador_worker.status_signal.connect(self.update_status)
        self.repasador_worker.finished.connect(self.on_reprocess_finished)
        self.repasador_worker.start()

    def on_reprocess_finished(self):
        self.btn_reprocess.setEnabled(True)
        self.btn_monitor.setEnabled(True)

    def update_status(self, message):
        self.lbl_status.setText(f"Estado: {message}")