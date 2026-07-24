# Punto de entrada de la aplicación OCR
import sys
import os
import subprocess

# --- PARCHE CORREGIDO PARA OCULTAR VENTANAS EN WINDOWS ---
if os.name == 'nt':
    CREATE_NO_WINDOW = 0x08000000
    original_popen = subprocess.Popen
    
    def patched_popen(*args, **kwargs):
        # 1. Ocultamos la ventana negra de la consola
        kwargs['creationflags'] = kwargs.get('creationflags', 0) | CREATE_NO_WINDOW
        
        # 2. Protegemos el proceso en el .exe inyectando un DEVNULL solo al canal de entrada,
        # respetando intactos los canales de salida (stdout/stderr) para no cegar a pdf2image.
        if kwargs.get('stdin') is None:
            kwargs['stdin'] = subprocess.DEVNULL
            
        return original_popen(*args, **kwargs)
    
    # Sobrescribimos el método global de subprocess
    subprocess.Popen = patched_popen
# ---------------------------------------------------------

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow
from utils.logger_config import logger

def main():
    try:
        logger.info("=== INICIANDO APLICACIÓN AUTOMATIZADA DE OCR ZONAL ===")
        
        # Inicializa el ciclo de vida de la aplicación en PyQt6
        app = QApplication(sys.argv)
        
        # Instancia la vista principal (Dashboard)
        ventana_principal = MainWindow()
        ventana_principal.show()
        
        # Ejecuta la aplicación y captura el código de salida al cerrar
        sys.exit(app.exec())
        
    except Exception as e:
        logger.critical(f"Error fatal inesperado en el punto de entrada main.py: {str(e)}", exc_info=True)

if __name__ == "__main__":
    main()