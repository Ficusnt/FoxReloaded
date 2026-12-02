# -*- mode: python ; coding: utf-8 -*-
# ATENCION: este spec vive en INSTALL/. PyInstaller hace os.chdir() a la
# carpeta donde está el spec antes de ejecutarlo, por lo que las rutas
# relativas (fox.py, ICON/) se resolverían contra INSTALL/ y romperían.
# Por eso todas las rutas del proyecto se construyen contra ROOT, deducida
# de la ubicación de este archivo (SPECPATH). No usar rutas relativas sueltas.
import os
import sys

from PyInstaller.utils.hooks import collect_dynamic_libs, collect_binaries

# ---------------------------------------------------------------------------
# cryptography (used by pdfplumber/pdfminer) bundles native extensions
# (e.g. the Rust-backed _rust module) that PyInstaller cannot discover
# through static analysis because they are loaded via importlib/ctypes at
# runtime. Without them the frozen app crashes with
# ImportError: DLL load failed while importing _rust.
#
# collect_dynamic_libs returns (source, dest) tuples with correct relative
# destination paths already — no manual path construction needed, and no
# duplication of .pyd files PyInstaller already auto-detects.
# ---------------------------------------------------------------------------
_crypto_binaries = collect_dynamic_libs("cryptography") + collect_binaries("cryptography")

# De-duplicate by destination path
_seen = set()
_crypto_binaries_unique = []
for _src, _dest in _crypto_binaries:
    if _dest not in _seen:
        _seen.add(_dest)
        _crypto_binaries_unique.append((_src, _dest))
_crypto_binaries = _crypto_binaries_unique

_crypto_hidden = [
    "cryptography.hazmat.primitives.ciphers._rust",
    "cryptography.hazmat.bindings._rust",
]

# SPECPATH = carpeta de este archivo (INSTALL/). ROOT = su carpeta padre.
ROOT = os.path.abspath(os.path.join(SPECPATH, os.pardir))


a = Analysis(
    [os.path.join(ROOT, 'SOURCE', 'fox.py')],
    pathex=[os.path.join(ROOT, 'SOURCE')],
    binaries=_crypto_binaries,
    datas=[],
    hiddenimports=['scraper', 'requests', 'bs4', 'pdfplumber', 'pdfminer', 'tkinter', 'tkinter.ttk', 'tkinter.filedialog', 'tkinter.messagebox', 'tkinter.simpledialog', '_version'] + _crypto_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[os.path.join(ROOT, 'SOURCE', '_runtime_hook_crypto.py')],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='FoxCapital',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[os.path.join(ROOT, 'ICON', 'fox.ico')] if sys.platform == 'win32' else [],
)
