# utils/logger_config.py
import logging
import os
import sys
from datetime import datetime

def get_persistent_root() -> str:
    """
    Retorna la ruta absoluta del directorio raíz persistente de la aplicación.
    Si está empaquetado (.exe), es la carpeta real donde vive el archivo .exe.
    Si está en modo desarrollo, retorna la raíz del proyecto.
    """
    if getattr(sys, 'frozen', False):
        # Carpeta física real donde el usuario colocó el ejecutable .exe
        return os.path.dirname(sys.executable)
    else:
        # Modo desarrollo: sube 2 niveles (desde utils/logger_config.py a la raíz)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def setup_logger():
    # Calculamos la ruta absoluta y segura para la carpeta de logs al lado del .exe
    base_dir = get_persistent_root()
    log_dir = os.path.join(base_dir, "logs")
    
    if not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Nombre del archivo basado en la fecha actual
    fecha_actual = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(log_dir, f"app_ocr_{fecha_actual}.log")

    # Configuración del formato del log
    log_format = "%(asctime)s - [%(levelname)s] - %(message)s (%(filename)s:%(lineno)d)"

    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler() # Para verlo también en la consola de comandos
        ]
    )

    # Le asignamos un nombre único al logger para evitar conflictos
    return logging.getLogger("app_ocr")

# Instancia global para importar en todos tus módulos
logger = setup_logger()
logger.info("Sistema de Logging inicializado correctamente en ruta absoluta persistente.")