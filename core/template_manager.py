#  core/template_manager.py

import json
import os
from utils.logger_config import logger

def save_template(template_name: str, dpi: int, zones: list, output_dir: str = "templates") -> bool:
    """
    Guarda las coordenadas de los rectángulos y sus variables asignadas en un archivo JSON.
    
    :param template_name: Nombre identificador de la plantilla (Ej: 'Factura_Proveedor').
    :param dpi: El DPI con el que se configuró el PDF (importante para la escala de píxeles).
    :param zones: Lista de diccionarios con la estructura [{"name": "Nro_Factura", "x": 10, "y": 20, "w": 100, "h": 50}]
    :param output_dir: Carpeta donde se almacenarán las plantillas.
    """
    try:     
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        # Limpiamos el nombre para evitar caracteres ilegales en archivos de Windows
        safe_name = "".join(c for c in template_name if c.isalnum() or c in (' ', '_', '-')).strip()
        filepath = os.path.join(output_dir, f"{safe_name}.json")
        
        template_data = {
            "template_name": safe_name,
            "dpi": dpi,
            "zones": zones
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(template_data, f, indent=4, ensure_ascii=False)
            
        logger.info(f"Plantilla '{safe_name}' exportada con éxito en: {filepath}")
        return True
    except Exception as e:
        logger.error(f"Error crítico al guardar el archivo JSON de la plantilla {template_name}: {str(e)}", exc_info=True)
        return False