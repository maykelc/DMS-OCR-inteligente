# services/fuzzy_reprocessor.py
import os
import re
from rapidfuzz import fuzz
from core.pdf_processor import convert_first_page_to_image
from core.ocr_engine import OCREngine
from services.file_mover import move_and_rename_pdf
from utils.logger_config import logger

class RepasadorInteligente:
    def __init__(self, template_data: dict, manual_folder: str):
        self.template_data = template_data
        self.manual_folder = manual_folder
        self.ocr_engine = OCREngine()
        
        # 1. Extraer el diccionario de clientes directamente de tu JSON
        self.reglas_destino = self.template_data.get("routing_rules", [])
        self.clientes_esperados = [
            regla["value"] for regla in self.reglas_destino if regla.get("variable") == "cliente"
        ]

    def extraer_texto_completo(self, pil_image) -> str:
        """Usa RapidOCR para leer TODA la página, ignorando las coordenadas."""
        import numpy as np
        import cv2
        open_cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        
        # Al no pasar coordenadas, RapidOCR lee la imagen completa
        results, _ = self.ocr_engine.engine(open_cv_image)
        if not results:
            return ""
        
        # Unir todas las líneas detectadas en un solo bloque de texto gigante (en mayúsculas)
        return " ".join([linea[1] for linea in results]).upper()

    def buscar_cliente_fuzzy(self, texto_completo: str) -> dict:
        """Busca el cliente usando Fuzzy Matching con un umbral de tolerancia del 80%."""
        mejor_coincidencia = {"cliente": "NO_DETECTADO", "score": 0, "carpeta": None}
        
        for regla in self.reglas_destino:
            cliente_esperado = regla["value"].upper()
            
            # partial_ratio busca si la palabra esperada está contenida dentro del texto gigante
            # tolerando errores tipográficos (Ej: ANASAG vs ANASAC)
            score = fuzz.partial_ratio(cliente_esperado, texto_completo)
            
            if score > mejor_coincidencia["score"]:
                mejor_coincidencia = {
                    "cliente": regla["value"], # Mantenemos el nombre original del JSON
                    "score": score,
                    "carpeta": regla["folder"]
                }
                
        # Si la similitud supera el 80%, consideramos que es un rescate exitoso
        if mejor_coincidencia["score"] >= 80:
            return mejor_coincidencia
        return {"cliente": "NO_DETECTADO", "score": 0, "carpeta": None}

    def buscar_datos_dinamicos(self, texto_completo: str) -> dict:
        """Usa Expresiones Regulares (Regex) para encontrar la OT y la Serie en todo el texto."""
        datos = {"ot": "NO_DETECTADO", "serie": "NO_DETECTADO"}
        
        # Buscar OT: Asume que es un número de 4 a 6 dígitos seguido OPCIONALMENTE de una letra [A-Z]?
        # Adaptado a las imágenes de tus documentos (Ej: captura "7168" y también "7168A")
        match_ot = re.search(r'(?:ORDEN|TRABAJO|OT).*?(\d{4,6}[A-Z]?)', texto_completo)
        if match_ot:
            datos["ot"] = match_ot.group(1)
            
        # Buscar Serie: Busca secuencias alfanuméricas largas después de la palabra "SERIE"
        match_serie = re.search(r'SERIE.*?([A-Z0-9]{8,15})', texto_completo)
        if match_serie:
            datos["serie"] = match_serie.group(1)
            
        return datos

    def procesar_rezagados(self):
        """Método principal que recorre la carpeta de Revisión Manual."""
        if not os.path.exists(self.manual_folder):
            logger.info("No existe la carpeta de revisión manual aún.")
            return

        archivos = [f for f in os.listdir(self.manual_folder) if f.lower().endswith('.pdf')]
        if not archivos:
            logger.info("No hay documentos pendientes en Revisión Manual.")
            return
            
        logger.info(f"♻️ Iniciando Repasador Inteligente para {len(archivos)} documentos...")

        for archivo in archivos:
            ruta_pdf = os.path.join(self.manual_folder, archivo)
            
            # 1. Convertir a imagen
            img = convert_first_page_to_image(ruta_pdf, dpi=self.template_data.get("dpi", 200))
            if not img:
                continue
                
            # 2. Extraer todo el texto
            texto_full = self.extraer_texto_completo(img)
            
            # 3. Rescatar Cliente (Fuzzy) y Datos (Regex)
            resultado_cliente = self.buscar_cliente_fuzzy(texto_full)
            datos_regex = self.buscar_datos_dinamicos(texto_full)
            
            # 4. Si logramos rescatar al cliente, reconstruimos y movemos
            if resultado_cliente["cliente"] != "NO_DETECTADO":
                cliente_rescatado = resultado_cliente["cliente"]
                carpeta_destino = resultado_cliente["carpeta"]
                
                # Reconstruir el nombre dinámico del JSON
                patron_nombre = self.template_data.get("naming_pattern", "{ot}-{cliente}-{serie}")
                nuevo_nombre = patron_nombre.replace("{cliente}", cliente_rescatado)
                nuevo_nombre = nuevo_nombre.replace("{ot}", datos_regex["ot"])
                nuevo_nombre = nuevo_nombre.replace("{serie}", datos_regex["serie"])
                nuevo_nombre = nuevo_nombre.upper()
                
                # Mover el archivo fuera de Revisión Manual hacia su destino final
                exito = move_and_rename_pdf(ruta_pdf, carpeta_destino, nuevo_nombre)
                if exito:
                    logger.info(f"✅ RESCATE EXITOSO: {archivo} -> {nuevo_nombre} (Similitud: {resultado_cliente['score']}%)")
            else:
                logger.warning(f"❌ IMPOSIBLE RESCATAR: {archivo} está demasiado borroso o no coincide con ninguna regla.")

        logger.info("♻️ Ciclo del Repasador finalizado.")