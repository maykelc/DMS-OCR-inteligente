# ui/template_editor.py

import io
from PyQt6.QtWidgets import (QWidget, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QFileDialog, QInputDialog, 
                             QMessageBox, QScrollArea, QComboBox)
from PyQt6.QtGui import QPainter, QPen, QColor, QPixmap, QImage, QFont
from PyQt6.QtCore import Qt, QRect, QPoint

from core.pdf_processor import convert_first_page_to_image
from core.template_manager import save_template
from utils.logger_config import logger

class DrawingCanvas(QLabel):
    """
    Lienzo interactivo que hereda de QLabel para mostrar la imagen del PDF 
    y permitir el dibujo de rectángulos mediante eventos del mouse.
    """
    def __init__(self):
        super().__init__()
        self.current_rect = QRect()
        self.start_point = QPoint()
        self.is_drawing = False
        self.saved_zones = []  # Lista de zonas: [{"name": str, "x": int, "y": int, "w": int, "h": int}]
        self.setCursor(Qt.CursorShape.CrossCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.pixmap():
            self.start_point = event.position().toPoint()
            self.current_rect = QRect(self.start_point, self.start_point)
            self.is_drawing = True
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_drawing:
            self.current_rect.setBottomRight(event.position().toPoint())
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_drawing:
            self.is_drawing = False
            # Ajustar el rectángulo en caso de que se dibuje de abajo hacia arriba o derecha a izquierda
            final_rect = self.current_rect.normalized()
            
            # Evitar registrar clics accidentales sin un área real
            if final_rect.width() > 10 and final_rect.height() > 10:
                # Solicitar de inmediato el nombre de la variable al usuario
                var_name, ok = QInputDialog.getText(
                    self, "Nueva Variable Zonal", 
                    "Introduce el nombre para esta variable (Ej: nro_factura):"
                )
                if ok and var_name.strip():
                    zone = {
                        "name": var_name.strip(),
                        "x": final_rect.x(),
                        "y": final_rect.y(),
                        "w": final_rect.width(),
                        "h": final_rect.height()
                    }
                    self.saved_zones.append(zone)
                    logger.info(f"Zona registrada visualmente: {zone}")
                else:
                    logger.info("Dibujo de zona cancelado por el usuario o nombre vacío.")
            
            self.current_rect = QRect()
            self.update()

    def paintEvent(self, event):
        # Primero dejamos que el QLabel dibuje la imagen del PDF de fondo
        super().paintEvent(event)
        if not self.pixmap():
            return
        painter = QPainter(self)
        # 1. Dibujar los rectángulos ya confirmados y guardados (En Verde)
        pen_saved = QPen(QColor(46, 204, 113), 2, Qt.PenStyle.SolidLine)
        painter.setPen(pen_saved)
        painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        
        for zone in self.saved_zones:
            rect = QRect(zone["x"], zone["y"], zone["w"], zone["h"])
            painter.drawRect(rect)
            # Dibujar una pequeña etiqueta con el nombre de la variable arriba del rectángulo
            painter.drawText(zone["x"], zone["y"] - 5, zone["name"])
            
        # 2. Dibujar el rectángulo que se está arrastrando en este instante (En Rojo discontinuo)
        if self.is_drawing:
            pen_drawing = QPen(QColor(231, 76, 60), 2, Qt.PenStyle.DashLine)
            painter.setPen(pen_drawing)
            painter.drawRect(self.current_rect)
        painter.end()


class TemplateEditorWindow(QMainWindow):
    """
    Ventana del Editor de Plantillas que gestiona la carga del PDF y los controles de guardado.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Editor de Plantillas de OCR Zonal")
        self.resize(1000, 700)
        self.current_pil_image = None
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()
        toolbar_layout = QHBoxLayout()

        # Controles superiores
        self.btn_load_pdf = QPushButton("📂 Cargar PDF Base")
        self.btn_load_pdf.clicked.connect(self.load_pdf_template)
        
        self.lbl_dpi = QLabel("Resolución DPI:")
        self.combo_dpi = QComboBox()
        self.combo_dpi.addItems(["150", "200", "250", "300"])
        self.combo_dpi.setCurrentText("200") # Default recomendado

        self.btn_save = QPushButton("💾 Guardar Plantilla (.json)")
        self.btn_save.clicked.connect(self.save_current_template)
        self.btn_save.setEnabled(False)

        toolbar_layout.addWidget(self.btn_load_pdf)
        toolbar_layout.addWidget(self.lbl_dpi)
        toolbar_layout.addWidget(self.combo_dpi)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(self.btn_save)

        # Área de Scroll para contener el lienzo 1:1
        self.scroll_area = QScrollArea()
        self.canvas = DrawingCanvas()
        self.scroll_area.setWidget(self.canvas)
        self.scroll_area.setWidgetResizable(True)

        main_layout.addLayout(toolbar_layout)
        main_layout.addWidget(self.scroll_area)

        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

    def load_pdf_template(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Seleccionar PDF Base para Plantilla", "", "Archivos PDF (*.pdf)")
        if not file_path:
            return
        try:
            dpi = int(self.combo_dpi.currentText())
            # Usamos nuestro core desarrollado en la Fase 2
            self.current_pil_image = convert_first_page_to_image(file_path, dpi=dpi)
            
            if self.current_pil_image:
                # Convertir PIL Image a QPixmap para PyQt6 de forma segura en memoria
                bytes_img = io.BytesIO()
                self.current_pil_image.save(bytes_img, format='PNG')
                qimg = QImage.fromData(bytes_img.getvalue())
                pixmap = QPixmap.fromImage(qimg)
                
                # Forzar al lienzo a tomar el tamaño exacto de la imagen en píxeles (Garantiza relación 1:1)
                self.canvas.setPixmap(pixmap)
                self.canvas.setFixedSize(pixmap.size())
                self.canvas.saved_zones = [] # Limpiar zonas previas
                self.btn_save.setEnabled(True)
                
                QMessageBox.information(self, "Éxito", "PDF cargado correctamente. Ya puedes arrastrar el mouse para definir zonas.")
            else:
                QMessageBox.critical(self, "Error", "No se pudo procesar el archivo PDF. Verifica los registros en la carpeta /logs.")
        except Exception as e:
            logger.error(f"Fallo al cargar el PDF en la interfaz del editor: {str(e)}", exc_info=True)

    def save_current_template(self):
        if not self.canvas.saved_zones:
            QMessageBox.warning(self, "Aviso", "No has dibujado ninguna zona con variables todavía.")
            return

        template_name, ok = QInputDialog.getText(self, "Nombre de la Plantilla", "Escribe el nombre para guardar este grupo de reglas:")
        if ok and template_name.strip():
            dpi = int(self.combo_dpi.currentText())
            # Invocamos la lógica del core para guardar el JSON
            exito = save_template(template_name.strip(), dpi, self.canvas.saved_zones)
            
            if exito:
                QMessageBox.information(self, "Completado", f"Plantilla '{template_name}' guardada correctamente.")
                self.close()
            else:
                QMessageBox.critical(self, "Error", "Ocurrió un error al intentar escribir el archivo de configuración.")