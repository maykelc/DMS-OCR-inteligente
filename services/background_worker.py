# services/background_worker.py

import os
import time
from PyQt6.QtCore import QThread, pyqtSignal
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Librerías para el procesamiento avanzado de imágenes
import cv2
import numpy as np
from PIL import Image

from core.pdf_processor import convert_first_page_to_image
from core.ocr_engine import OCREngine
from core.rules_manager import load_template_data
from services.file_mover import move_and_rename_pdf
from utils.logger_config import logger

def stabilize_and_deskew_image(pil_img):
    """
    Algoritmo de alineación: Detecta la inclinación de los documentos escaneados 
    y los endereza automáticamente para que los recuadros del OCR Zonal coincidan.
    """
    try:
        # Convertir imagen PIL a formato OpenCV (RGB a BGR)
        img_rgb = np.array(pil_img.convert("RGB"))
        img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        
        # Aplicar un umbral adaptativo para resaltar bloques de texto/líneas
        thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
        
        # Encontrar las coordenadas de todos los píxeles negros (texto)
        pts = np.argwhere(thresh > 0)
        if len(pts) > 0:
            # Calcular el rectángulo de área mínima que encierra al texto
            rect = cv2.minAreaRect(pts)
            angle = rect[-1]
            
            # Normalizar el ángulo devuelto por OpenCV según la inclinación del escáner
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
            
            # Corregir la rotación si la inclinación es moderada (tolerancia real de escáner)
            if 0.5 < abs(angle) < 15:
                (h, w) = img_bgr.shape[:2]
                center = (w // 2, h // 2)
                # Crear matriz de rotación con fondo blanco para los bordes nuevos
                M = cv2.getRotationMatrix2D(center, angle, 1.0)
                img_bgr = cv2.warpAffine(img_bgr, M, (w, h), flags=cv2.INTER_CUBIC, 
                                         borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
                logger.info(f"Alineación automática: Documento enderezado ({round(angle, 2)} grados).")

        # Devolver la imagen estabilizada en formato PIL
        img_res = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        return Image.fromarray(img_res)
    except Exception as e:
        logger.error(f"No se pudo ejecutar la estabilización de imagen: {str(e)}")
        return pil_img  # Retorno seguro de la imagen original si falla el algoritmo


class PDFProcessingHandler(FileSystemEventHandler):
    def __init__(self, template_data: dict, input_folder: str, signal_emitter):
        self.template_data = template_data
        self.input_folder = input_folder
        self.signal_emitter = signal_emitter
        self.ocr_engine = OCREngine()

    def on_created(self, event):
        if event.is_directory:
            return
            
        file_path = event.src_path
        if not file_path.lower().endswith(".pdf"):
            return

        # Pausa de estabilidad para asegurar que el escáner terminó de escribir el archivo
        time.sleep(1.5) 
        self.process_pdf(file_path)

    def process_pdf(self, pdf_path: str):
        try:
            filename = os.path.basename(pdf_path)
            logger.info(f"--- INICIANDO PROCESAMIENTO: {filename} ---")

            # 1. Extraer primera hoja a imagen limpia
            dpi = self.template_data.get("dpi", 200)
            img_raw = convert_first_page_to_image(pdf_path, dpi=dpi)
            
            if not img_raw:
                raise ValueError("No se pudo extraer la imagen del PDF.")

            # 2. Estabilizar y normalizar el documento (Enderezar giros del escáner)
            img_stabilized = stabilize_and_deskew_image(img_raw)

            # 3. Leer las variables zonales sobre la imagen corregida
            extracted_data = {}
            zonas = self.template_data.get("zones", [])
            datos_faltantes = []

            for zona in zonas:
                texto = self.ocr_engine.extract_text_from_zone(img_stabilized, zona)
                # Limpieza básica de caracteres extraños del OCR y remoción de saltos de línea
                texto = texto.strip().replace("\n", " ") if texto else ""
                
                if not texto or texto == "":
                    datos_faltantes.append(zona['name'])
                    texto = "NO_DETECTADO"
                
                extracted_data[zona['name']] = texto

            # 4. Armar nombre dinámico y FORZAR MAYÚSCULAS
            patron_nombre = self.template_data.get("naming_pattern", "DOCUMENTO_SIN_NOMBRE")
            nuevo_nombre = patron_nombre
            for var_name, var_value in extracted_data.items():
                nuevo_nombre = nuevo_nombre.replace(f"{{{var_name}}}", var_value)
            
            # REQUERIMIENTO 2: Todo el nombre pasa a mayúsculas de manera estricta
            nuevo_nombre = nuevo_nombre.upper()

            # 5. Evaluar Reglas de Destino
            reglas = self.template_data.get("routing_rules", [])
            carpeta_destino = None

            for regla in reglas:
                var_evaluar = regla.get("variable")
                operador = regla.get("operator")
                valor_esperado = regla.get("value", "").lower().strip()
                valor_obtenido = extracted_data.get(var_evaluar, "").lower().strip()

                if operador == "Igual a" and valor_obtenido == valor_esperado:
                    carpeta_destino = regla.get("folder")
                    break
                elif operador == "Contiene" and valor_esperado in valor_obtenido:
                    carpeta_destino = regla.get("folder")
                    break

            # Si cae en revisión manual, se activa una advertencia visible
            if not carpeta_destino:
                warning_msg = f"⚠️ ADVERTENCIA: {filename} enviado a Revisión Manual (No cumplió reglas)."
                logger.warning(warning_msg)
                self.signal_emitter.emit(warning_msg) # REQUERIMIENTO 1: Mostrar en la interfaz solo si es warning
                carpeta_destino = os.path.join(self.input_folder, "Revisión_Manual")

            if datos_faltantes and carpeta_destino:
                logger.warning(f"Campos incompletos en {filename}: {', '.join(datos_faltantes)}")

            # 6. MOVER ARCHIVO ORIGINAL COMPLETE
            exito = move_and_rename_pdf(pdf_path, carpeta_destino, nuevo_nombre)
            
            # REQUERIMIENTO 1: Si tiene éxito, se procesa en silencio (no se envía señal de texto a la UI)
            if not exito:
                self.signal_emitter.emit(f"❌ Error crítico al mover el archivo: {filename}")

        except Exception as e:
            error_msg = f"❌ Error procesando {os.path.basename(pdf_path)}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            self.signal_emitter.emit(error_msg)


class MonitorWorker(QThread):
    status_signal = pyqtSignal(str)

    def __init__(self, template_name: str, input_folder: str):
        super().__init__()
        self.template_name = template_name
        self.input_folder = input_folder
        self.observer = None
        self.is_running = False

    def run(self):
        try:
            self.is_running = True
            template_data = load_template_data(self.template_name)
            
            if not template_data:
                self.status_signal.emit("⚠️ Error: Plantilla de configuración no encontrada.")
                return

            event_handler = PDFProcessingHandler(template_data, self.input_folder, self.status_signal)
            
            self.observer = Observer()
            self.observer.schedule(event_handler, self.input_folder, recursive=False)
            self.observer.start()
            
            self.status_signal.emit(f"🔍 Monitoreo Inteligente Activo en: {os.path.basename(self.input_folder)}")
            logger.info(f"Iniciando vigilancia de carpeta: {self.input_folder}")

            while self.is_running:
                time.sleep(1)
                
        except Exception as e:
            logger.critical(f"El motor de monitoreo falló: {str(e)}", exc_info=True)
            self.status_signal.emit("❌ Error crítico en el motor de monitoreo.")

    def stop(self):
        self.is_running = False
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.status_signal.emit("⏹️ Monitoreo detenido.")
            logger.info("El monitoreo de carpeta ha sido detenido por el usuario.")