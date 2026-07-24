# services/file_mover.py
import os
import shutil
from utils.logger_config import logger

def move_and_rename_pdf(original_pdf_path: str, destination_folder: str, new_filename: str) -> bool:
    """
    Mueve el archivo original completo a una nueva carpeta y lo renombra.
    No realiza copias, mueve el documento físico de raíz.
    """
    try:
        if not os.path.exists(original_pdf_path):
            raise FileNotFoundError(f"El archivo origen no existe: {original_pdf_path}")

        if not os.path.exists(destination_folder):
            os.makedirs(destination_folder)
            logger.info(f"Se creó la carpeta de destino: {destination_folder}")

        # Asegurarnos de que el nuevo nombre termine en .pdf
        if not new_filename.lower().endswith(".pdf"):
            new_filename += ".pdf"
            
        # Limpiar caracteres inválidos para nombres de archivo en Windows
        valid_chars = "-_.() abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        safe_filename = ''.join(c for c in new_filename if c in valid_chars)

        final_path = os.path.join(destination_folder, safe_filename)

        # Usamos shutil.move para MOVER y RENOMBRAR en un solo paso
        shutil.move(original_pdf_path, final_path)
        return True

    except Exception as e:
        logger.error(f"Error crítico en file_mover al intentar mover {original_pdf_path}: {str(e)}", exc_info=True)
        return False 