# -*- mode: python ; coding: utf-8 -*-
# ATENCION: este spec vive en INSTALL/. PyInstaller hace os.chdir() a la
# carpeta donde está el spec antes de ejecutarlo, por lo que las rutas
# relativas (fox.py, ICON/) se resolverían contra INSTALL/ y romperían.
# Por eso todas las rutas del proyecto se construyen contra ROOT, deducida
# de la ubicación de este archivo (SPECPATH). No usar rutas relativas sueltas.
import os
import sys

from PyInstaller.utils.hooks import collect_dynamic_libs

# ---------------------------------------------------------------------------
# cryptography (used by pdfplumber/pdfminer) bundles native extensions
# (e.g. the Rust-backed _rust module) that PyInstaller cannot discover
# through static analysis because they are loaded via importlib/ctypes at
# runtime. Without them the frozen app crashes with
# ImportError: DLL load failed while importing _rust.
#
# Strategy: collect_dynamic_libs for proper relative paths, PLUS explicit
# binaries for DLLs that live OUTSIDE the cryptography package (e.g.
# python3t.dll in Python's DLLs dir, which _rust.pyd depends on on GH
# runners where cryptography installs no sibling .dll files).
# ---------------------------------------------------------------------------
_crypto_binaries = list(collect_dynamic_libs("cryptography"))

try:
    import cryptography
    _CRYPTO_ROOT = os.path.dirname(cryptography.__file__)
except ImportError:
    _CRYPTO_ROOT = None

if _CRYPTO_ROOT and os.path.isdir(_CRYPTO_ROOT):
    for _root, _dirs, _files in os.walk(_CRYPTO_ROOT):
        for _fname in _files:
            if _fname.endswith(".dll"):
                _src = os.path.join(_root, _fname)
                _dest = os.path.join("cryptography", os.path.relpath(_src, _CRYPTO_ROOT))
                _crypto_binaries.append((_src, _dest))

# Bundle Python's DLLs directory — _rust.pyd depends on system DLLs like
# python3t.dll that may live outside cryptography/. This catches everything
# PyInstaller's static analysis might miss.
_PYTHON_DLLS_DIR = os.path.join(sys.prefix, "DLLs")
if os.path.isdir(_PYTHON_DLLS_DIR):
    for _fname in os.listdir(_PYTHON_DLLS_DIR):
        if _fname.endswith(".dll"):
            _src = os.path.join(_PYTHON_DLLS_DIR, _fname)
            _dest = os.path.join("cryptography", _fname)
            _crypto_binaries.append((_src, _dest))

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
