# core/rules_manager.py
import os
import json
from utils.logger_config import logger

TEMPLATE_DIR = "templates"

def get_available_templates() -> list:
    """Busca y retorna una lista con los nombres de todas las plantillas JSON disponibles."""
    try:
        if not os.path.exists(TEMPLATE_DIR):
            return []
        return [f.replace(".json", "") for f in os.listdir(TEMPLATE_DIR) if f.endswith(".json")]
    except Exception as e:
        logger.error(f"Error al listar plantillas en rules_manager: {str(e)}", exc_info=True)
        return []

def load_template_data(template_name: str) -> dict:
    """Carga el contenido completo de una plantilla JSON específica."""
    try:
        filepath = os.path.join(TEMPLATE_DIR, f"{template_name}.json")
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"No se encontró el archivo de la plantilla: {filepath}")
            
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error al cargar datos de la plantilla {template_name}: {str(e)}", exc_info=True)
        return {}

def save_rules_to_template(template_name: str, naming_pattern: str, routing_rules: list) -> bool:
    """
    Inyecta o actualiza el patrón de renombrado y las reglas de destino en el JSON de la plantilla.
    
    :param routing_rules: Lista de diccionarios con la estructura:
                          [{"variable": "Tipo", "operator": "Igual a", "value": "Factura", "folder": "C:/Ruta"}]
    """
    try:
        logger.info(f"Guardando reglas de nomenclatura y enrutamiento para: {template_name}")
        filepath = os.path.join(TEMPLATE_DIR, f"{template_name}.json")
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"No se puede aplicar reglas a una plantilla inexistente: {filepath}")
            
        # Leemos los datos actuales para no borrar las coordenadas de la Fase 3
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        # Añadimos o actualizamos las llaves de la Fase 4
        data["naming_pattern"] = naming_pattern.strip()
        data["routing_rules"] = routing_rules
        
        # Reescribimos el archivo con la información combinada
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            
        logger.info(f"Reglas guardadas exitosamente en {filepath}")
        return True
    except Exception as e:
        logger.error(f"Error crítico al guardar reglas en el JSON de {template_name}: {str(e)}", exc_info=True)
        return False