"""
Runtime hook for cryptography native dependencies.

When PyInstaller freezes the app, _rust.pyd (a Rust-backed extension module
used by cryptography) is bundled, but its dependent DLLs may end up in
different subdirectories under the cryptography package, or outside it
entirely (e.g. python3t.dll in Python's DLLs dir). Windows needs those
directories on the DLL search path when loading _rust.pyd, so we add both
_MEIPASS and the Python DLLs directory to add_dll_directory().
"""
import os
import sys

if getattr(sys, "frozen", False):
    _meipass = getattr(sys, "_MEIPASS", None)
    if _meipass:
        _dll_dirs = []

        # Every directory under the bundled cryptography package that
        # contains .dll files (PyInstaller preserves package layout under
        # _MEIPASS/cryptography/).
        _crypto_root = os.path.join(_meipass, "cryptography")
        if os.path.isdir(_crypto_root):
            for _root, _dirs, _files in os.walk(_crypto_root):
                if any(_f.endswith(".dll") for _f in _files):
                    _dll_dirs.append(_root)

        # python3t.dll lives at the bundle root inside cryptography/ per
        # the spec, but its directory is already _MEIPASS itself; add
        # _MEIPASS as a catch-all for anything else PyInstaller placed
        # at the top level.
        _dll_dirs.append(_meipass)

        if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
            for _d in _dll_dirs:
                try:
                    os.add_dll_directory(_d)
                except Exception:
                    pass
        # Fallback for older Windows / non-Windows
        os.environ["PATH"] = (
            os.pathsep.join(_dll_dirs)
            + os.pathsep
            + os.environ.get("PATH", "")
        )
