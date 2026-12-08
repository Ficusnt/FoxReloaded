# -*- mode: python ; coding: utf-8 -*-
# ATENCION: este spec vive en INSTALL/. PyInstaller hace os.chdir() a la
# carpeta donde está el spec antes de ejecutarlo, por lo que las rutas
# relativas (fox.py, ICON/) se resolverían contra INSTALL/ y romperían.
# Por eso todas las rutas del proyecto se construyen contra ROOT, deducida
# de la ubicación de este archivo (SPECPATH). No usar rutas relativas sueltas.
import os
import sys

# cryptography (used by pdfplumber/pdfminer) bundles native extensions
# (e.g. the Rust-backed _rust module) that PyInstaller cannot always
# discover through static analysis. Without them the frozen app crashes
# with ImportError: DLL load failed while importing _rust.
#
# Strategy: walk the cryptography package directory ourselves and add
# every .dll with a flat basename destination, so PyInstaller never
# tries to extract a DLL into a directory named after itself.
# Python's own DLLs dir is also scanned for strays (e.g. python3t.dll).
_crypto_binaries = []
_seen = set()

try:
    import cryptography
    _crypt_root = os.path.dirname(cryptography.__file__)
    if _crypt_root and os.path.isdir(_crypt_root):
        for _root, _dirs, _files in os.walk(_crypt_root):
            for _f in _files:
                if _f.endswith(".dll") and _f not in _seen:
                    _seen.add(_f)
                    _crypto_binaries.append(
                        (os.path.join(_root, _f), ".")
                    )
except ImportError:
    pass

_DLLS_DIR = os.path.join(sys.prefix, "DLLs")
if os.path.isdir(_DLLS_DIR):
    for _f in os.listdir(_DLLS_DIR):
        if _f.endswith(".dll") and _f not in _seen:
            _seen.add(_f)
            _crypto_binaries.append(
                (os.path.join(_DLLS_DIR, _f), ".")
            )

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
    name='KitsuKeisuuWin',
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
