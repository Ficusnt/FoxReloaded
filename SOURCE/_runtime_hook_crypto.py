"""
Runtime hook for cryptography native dependencies.

When PyInstaller freezes the app, _rust.pyd (a Rust-backed extension module
used by cryptography) is bundled, but its dependent DLLs (e.g. OpenSSL's
libcrypto-*.dll) may end up in different subdirectories under the cryptography
package. Windows needs those directories on the DLL search path when loading
_rust.pyd — modifying PATH alone is unreliable for .pyd dependencies, so we
use os.add_dll_directory() pointing at the entire PyInstaller extraction root
(_MEIPASS), which covers every bundled DLL no matter where it landed.
"""
import os
import sys

if getattr(sys, "frozen", False):
    _meipass = getattr(sys, "_MEIPASS", None)
    if _meipass:
        if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(_meipass)
            except Exception:
                pass
        # Fallback for older Windows / non-Windows
        os.environ["PATH"] = (
            _meipass
            + os.pathsep
            + os.environ.get("PATH", "")
        )
