# core/ocr_engine.py

import cv2
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR
from utils.logger_config import logger

class OCREngine:
    def __init__(self):
        """
        Constructor de la clase. Inicializa el motor de inteligencia artificial de RapidOCR.
        """
        try:
            # Inicializa las redes neuronales ONNX de RapidOCR de manera local y ligera
            self.engine = RapidOCR()
        except Exception as e:
            logger.critical(f"Error fatal al intentar inicializar los modelos de RapidOCR: {str(e)}", exc_info=True)
            self.engine = None

    def extract_text_from_zone(self, pil_image: Image.Image, coordinates: dict) -> str:
        """
        Recorta un área específica (rectángulo zonal) de una imagen y extrae el texto contenido.
        
        :param pil_image: Imagen completa de la página en formato PIL.
        :param coordinates: Diccionario con las coordenadas del rectángulo {'x': int, 'y': int, 'w': int, 'h': int}.
        :return: String con el texto limpio que ha sido reconocido por el OCR.
        """
        try:
            if self.engine is None:
                raise RuntimeError("No se puede ejecutar el OCR debido a que el motor no fue inicializado correctamente.")

            # Convertimos la imagen de formato PIL (RGB) a formato OpenCV / NumPy (BGR) para un procesamiento preciso
            open_cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            
            # Extraemos las dimensiones del diccionario de coordenadas
            x = coordinates.get('x', 0)
            y = coordinates.get('y', 0)
            w = coordinates.get('w', 0)
            h = coordinates.get('h', 0)
            
            # Verificación de los límites del lienzo de la imagen para evitar desbordamientos de memoria
            img_h, img_w, _ = open_cv_image.shape
            if x + w > img_w or y + h > img_h:
                logger.warning(f"Las coordenadas de la zona [{x}, {y}, {w}, {h}] exceden los límites reales de la imagen [{img_w}, {img_h}].")
            
            # Recorte Zonal (Crop) usando el slicing indexado de matrices de NumPy [Filas_Y, Columnas_X]
            cropped_zone = open_cv_image[y:y+h, x:x+w]
            
            # Validamos que el fragmento recortado sea válido y contenga píxeles
            if cropped_zone.size == 0:
                raise ValueError(f"El recorte de la zona con dimensiones x:{x}, y:{y}, w:{w}, h:{h} generó un lienzo vacío.")

            # Ejecutamos el OCR zonal. 
            # RapidOCR procesa la imagen y devuelve una tupla: (resultados, tiempo_demorado)
            # Donde 'resultados' es una lista con la estructura: [[coordenadas_caja], "Texto_Detectado", porcentaje_precision]
            results, _ = self.engine(cropped_zone)
            
            texto_final = ""
            if results:
                # Extraemos los textos de todas las líneas detectadas dentro del mismo cuadro y los unimos
                lineas_de_texto = [linea[1] for linea in results]
                texto_final = " ".join(lineas_de_texto).strip()
            return texto_final

        except Exception as e:
            logger.error(f"Error en ocr_engine.py al intentar extraer texto de la zona asignada: {str(e)}", exc_info=True)
            return ""