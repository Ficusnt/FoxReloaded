"""
Runtime hook for cryptography native dependencies.

When PyInstaller freezes the app, _rust.pyd (a Rust-backed extension module
used by cryptography) is bundled, but its dependent DLLs (e.g. OpenSSL's
libcrypto-*.dll) may end up in different subdirectories. Windows only looks
for a .pyd's DLL dependencies in the .pyd's own directory and on PATH, so we
add every directory under the bundled cryptography package that contains
.dll files to PATH at startup.
"""
import os
import sys

if getattr(sys, "frozen", False):
    _meipass = getattr(sys, "_MEIPASS", None)
    if _meipass:
        _crypto_root = os.path.join(_meipass, "cryptography")
        if os.path.isdir(_crypto_root):
            _extra = []
            for _root, _dirs, _files in os.walk(_crypto_root):
                if any(_f.endswith(".dll") for _f in _files):
                    _extra.append(_root)
            if _extra:
                os.environ["PATH"] = (
                    os.pathsep.join(_extra)
                    + os.pathsep
                    + os.environ.get("PATH", "")
                )
