# -*- mode: python ; coding: utf-8 -*-
# ATENCION: este spec vive en INSTALL/. PyInstaller hace os.chdir() a la
# carpeta donde está el spec antes de ejecutarlo, por lo que las rutas
# relativas (fox.py, ICON/) se resolverían contra INSTALL/ y romperían.
# Por eso todas las rutas del proyecto se construyen contra ROOT, deducida
# de la ubicación de este archivo (SPECPATH). No usar rutas relativas sueltas.
import os
import sys

from PyInstaller.utils.hooks import collect_dynamic_libs

# cryptography (used by pdfplumber/pdfminer) bundles native extensions
# (e.g. the Rust-backed _rust module) that PyInstaller cannot discover
# through static analysis because they are loaded via importlib/ctypes at
# runtime. Without them the frozen app crashes with
# ImportError: DLL load failed while importing _rust.
#
# collect_dynamic_libs finds every DLL inside the cryptography package.
# We flatten every destination to a bare filename (no subdirectory
# components) so PyInstaller never tries to extract a DLL into a
# directory named after itself (e.g. libcrypto-3.dll\libcrypto-3.dll).
# Python's own DLLs dir is also scanned for any stray DLLs _rust.pyd
# might need (e.g. python3t.dll), skipping anything already covered.
_crypto_binaries = []
_seen_dests = set()

for _src, _dest in collect_dynamic_libs("cryptography"):
    _flat = os.path.basename(_dest)
    if _flat not in _seen_dests:
        _seen_dests.add(_flat)
        _crypto_binaries.append((_src, _flat))

_PYTHON_DLLS_DIR = os.path.join(sys.prefix, "DLLs")
if os.path.isdir(_PYTHON_DLLS_DIR):
    for _fname in os.listdir(_PYTHON_DLLS_DIR):
        if _fname.endswith(".dll") and _fname not in _seen_dests:
            _src = os.path.join(_PYTHON_DLLS_DIR, _fname)
            _seen_dests.add(_fname)
            _crypto_binaries.append((_src, _fname))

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
    name='FoxCapitalWin',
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
