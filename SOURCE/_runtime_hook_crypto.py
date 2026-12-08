"""
Runtime hook for cryptography native dependencies.

When PyInstaller freezes the app, _rust.pyd (a Rust-backed extension module
used by cryptography) is bundled, but its dependent DLLs (OpenSSL's libcrypto,
python3t.dll, etc.) may end up at the bundle root or outside the cryptography
package entirely. Windows needs those directories on the DLL search path when
loading _rust.pyd, so we add _MEIPASS itself (where all DLLs now live after
the spec fix) plus any cryptography subdirectories that contain .dll files.
"""
import os
import sys

if getattr(sys, "frozen", False):
    _meipass = getattr(sys, "_MEIPASS", None)
    if _meipass:
        _dll_dirs = []

        # _MEIPASS itself: all cryptography + Python DLLs are placed here by
        # the spec (flat layout), so _rust.pyd finds its dependencies here.
        _dll_dirs.append(_meipass)

        # Every directory under the bundled cryptography package that
        # contains .dll files (belt-and-suspenders for any nested DLLs).
        _crypto_root = os.path.join(_meipass, "cryptography")
        if os.path.isdir(_crypto_root):
            for _root, _dirs, _files in os.walk(_crypto_root):
                if any(_f.endswith(".dll") for _f in _files):
                    _dll_dirs.append(_root)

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
