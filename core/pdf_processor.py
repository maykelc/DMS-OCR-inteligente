# core/pdf_processor.py
import os
import sys
import subprocess
from pdf2image import convert_from_path
from utils.logger_config import logger



def get_poppler_path():
    """
    Calcula de forma dinámica la ruta de la carpeta bin de Poppler,
    asegurando compatibilidad tanto en modo desarrollo como dentro del .exe compilado.
    """
    # Si la aplicación está corriendo empaquetada por PyInstaller (.exe)
    if getattr(sys, 'frozen', False):
        # Carpeta temporal donde PyInstaller extrae los binarios empaquetados
        base_dir = sys._MEIPASS
    else:
        # Si corre en modo script de desarrollo (sube 2 niveles desde core/pdf_processor.py)
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    poppler_bin_path = os.path.join(base_dir, "binaries", "poppler", "bin")
    return poppler_bin_path

def convert_first_page_to_image(pdf_path: str, dpi: int = 200):
    """
    Convierte la primera página de un PDF en una imagen usando la ruta portátil de Poppler.
    """
    try:        
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"El archivo PDF no existe en la ruta especificada: {pdf_path}")
        
        # Obtenemos la ruta de los binarios locales (temporales en .exe o locales en desarrollo)
        poppler_path = get_poppler_path()
        
        # --- CRÍTICO PARA LAS DLLs EN EL .EXE ---
        # Forzamos que la carpeta interna de Poppler esté en el PATH del sistema para este proceso.
        # De esta forma, 'pdfinfo.exe' sabrá dónde encontrar a 'cairo.dll', 'freetype.dll', etc.
        if poppler_path not in os.environ.get("PATH", ""):
            os.environ["PATH"] = poppler_path + os.pathsep + os.environ.get("PATH", "")
        
        # Pasamos la ruta explícita a pdf2image. Así no depende del PATH de Windows de la PC cliente.
        paginas = convert_from_path(
            pdf_path, 
            dpi=dpi, 
            first_page=1, 
            last_page=1, 
            poppler_path=poppler_path
        )
        if not paginas:
            raise ValueError("El proceso de conversión terminó sin retornar páginas válidas.")
            
        return paginas[0]
        
    except Exception as e:
        logger.error(f"Error crítico en pdf_processor.py al convertir PDF a imagen: {str(e)}", exc_info=True)
        return None