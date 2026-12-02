# -*- mode: python ; coding: utf-8 -*-
# ATENCION: este spec vive en INSTALL/. PyInstaller hace os.chdir() a la
# carpeta donde está el spec antes de ejecutarlo, por lo que las rutas
# relativas (fox.py, ICON/) se resolverían contra INSTALL/ y romperían.
# Por eso todas las rutas del proyecto se construyen contra ROOT, deducida
# de la ubicación de este archivo (SPECPATH). No usar rutas relativas sueltas.
import os
import sys

# ---------------------------------------------------------------------------
# cryptography (used by pdfplumber/pdfminer) bundles native extensions
# (e.g. the Rust-backed _rust module) that PyInstaller cannot discover
# through static analysis because they are loaded via importlib/ctypes at
# runtime. Without them the frozen app crashes with
# ImportError: DLL load failed while importing _rust.
#
# We import the installed cryptography package and walk its directory to
# grab every native binary (.dll / .pyd / .so), then explicitly register
# the dynamically-loaded _rust modules as hidden imports.
# ---------------------------------------------------------------------------
try:
    import cryptography
    _CRYPTO_ROOT = os.path.dirname(cryptography.__file__)
except ImportError:
    _CRYPTO_ROOT = None

_crypto_binaries = []
if _CRYPTO_ROOT and os.path.isdir(_CRYPTO_ROOT):
    for _root, _dirs, _files in os.walk(_CRYPTO_ROOT):
        for _fname in _files:
            if _fname.endswith((".dll", ".pyd", ".so", ".dylib")):
                _src = os.path.join(_root, _fname)
                _rel = os.path.relpath(_src, _CRYPTO_ROOT)
                _dest = os.path.join("cryptography", _rel)
                _crypto_binaries.append((_src, _dest))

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
    runtime_hooks=[],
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
    upx=True,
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
