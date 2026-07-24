# -*- mode: python ; coding: utf-8 -*-
import sys
import os
from PyInstaller.utils.hooks import collect_submodules, collect_data_files # <--- IMPORTANTE

block_cipher = None

# Recopilamos automáticamente todos los sub-módulos de rapidocr para no tener errores
hidden_imports_ocr = collect_submodules('rapidocr_onnxruntime')
ocr_data = collect_data_files('rapidocr_onnxruntime') # <--- ESTO ES LO QUE FALTA

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets/glulu.jpeg', 'assets'),
        ('binaries/poppler/bin/*', 'binaries/poppler/bin'),
        # Ya no necesitamos copiar la carpeta rapidocr_onnxruntime aquí,
        # lo haremos mediante hiddenimports para que PyInstaller encuentre las rutas bien.
    ] + ocr_data,
    hiddenimports=[
        'pdf2image',
        'PIL',
        'watchdog',
        'rapidfuzz',
        'PyQt6',
        'cv2',
        'numpy',
        'pyclipper',
        'six',
        'shapely',
    ] + hidden_imports_ocr, # <--- Añadimos todo lo que encontramos
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'scipy',
        'PyQt5',
        'PySide6',
        'pytesseract'
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='GLulu - DMS Inteligente',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False, # Si el error persiste, cámbialo a True para ver el error en consola
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/glulu.jpeg'
)