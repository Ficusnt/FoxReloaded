"""
Runtime hook for cryptography native dependencies.

When PyInstaller freezes the app, _rust.pyd (a Rust-backed extension module
used by cryptography) is bundled, but its dependent DLLs (e.g. OpenSSL's
libcrypto-*.dll) live in different subdirectories under the cryptography
package. Windows needs those directories on the DLL search path when loading
_rust.pyd — modifying PATH alone is unreliable for .pyd dependencies, so we
use os.add_dll_directory() (Windows 8+) as the primary mechanism, with PATH
as a fallback.
"""
import os
import sys

if getattr(sys, "frozen", False):
    _meipass = getattr(sys, "_MEIPASS", None)
    if _meipass:
        _crypto_root = os.path.join(_meipass, "cryptography")
        if os.path.isdir(_crypto_root):
            _dll_dirs = []
            for _root, _dirs, _files in os.walk(_crypto_root):
                if any(_f.endswith(".dll") for _f in _files):
                    _dll_dirs.append(_root)
            if _dll_dirs:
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
