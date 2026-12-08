#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py — Compila KitsuKeisuu con PyInstaller usando KitsuKeisuu.spec.

OS-agnóstico: detecta dónde se ejecuta y genera el ejecutable correcto.
    - Windows:  KitsuKeisuu.exe   (con icono ICON/fox.ico)
    - Linux:    KitsuKeisuu       (ELF, sin icono)

El ejecutable final queda en la raíz del proyecto; build/ y dist/ se
borran (son intermedios). En debug/ se guarda warn-KitsuKeisuu.txt con
los avisos de dependencias de PyInstaller.

Uso:
    python build.py
"""
import os
import shutil
import subprocess
import sys
import time

# build.py vive en SOURCE/; la raíz del proyecto es su carpeta padre.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "INSTALL", "KitsuKeisuu.spec")
DEBUG_DIR = os.path.join(ROOT, "debug")
IS_WIN = os.name == "nt"

# Nombre que produce el spec de PyInstaller (estable, sin versión).
SPEC_EXE_NAME = "KitsuKeisuuWin"


def read_version():
    """Lee la versión del archivo VERSION en la raíz del proyecto."""
    version_file = os.path.join(ROOT, "VERSION")
    try:
        with open(version_file, encoding="utf-8") as f:
            v = f.read().strip()
        if v:
            return v
    except OSError:
        pass
    return "2.0"


# Nombre final del ejecutable en la raíz, con la versión embebida.
VERSION = read_version()
OUT_NAME = f"KitsuKeisuu-Win-{VERSION}.exe" if IS_WIN else f"KitsuKeisuu-Tux-{VERSION}"


def _rmtree(folder):
    """Borra un directorio; reintenta ante bloqueos transitorios (Windows:
    Explorer/antivirus a veces retienen el folder por unos instantes)."""
    if not os.path.isdir(folder):
        return
    print(f"  limpiando {os.path.basename(folder)}/")
    for attempt in range(4):
        try:
            shutil.rmtree(folder)
            return
        except OSError as exc:
            if attempt == 3:
                # Bloqueo persistente (antivirus, un exe abierto): avisamos y seguimos.
                print(f"  (aviso) no se pudo limpiar {folder}: {exc}")
            else:
                time.sleep(0.4)


def main():
    print("=" * 60)
    print(f"  KitsuKeisuu build ({'Windows' if IS_WIN else 'Linux'})")
    print("=" * 60)

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("ERROR: no se encontró PyInstaller. Instalá las dependencias:")
        print("  Windows:  python -m pip install -r requirements.txt")
        print("  Linux:    ./install.sh   (crea/usa .venv e instala)")
        sys.exit(1)

    # Limpieza previa para una build reproducible
    for folder in ("build", "dist"):
        _rmtree(os.path.join(ROOT, folder))
    _rmtree(DEBUG_DIR)
    root_exe = os.path.join(ROOT, OUT_NAME)
    if os.path.isfile(root_exe):
        print(f"  removiendo {OUT_NAME}")
        try:
            os.remove(root_exe)
        except OSError as exc:
            print(f"  (aviso) no se pudo remover {OUT_NAME}: {exc}")

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", SPEC]
    print("  compilando con PyInstaller...")
    ret = subprocess.run(cmd, cwd=ROOT)
    if ret.returncode != 0:
        # Dejamos build/ y dist/ para poder depurar (warn-*.txt, xref).
        print("ERROR: falló la compilación. Se conservó build/ para depurar.")
        sys.exit(ret.returncode)

    # PyInstaller escribe dist/<SPEC_EXE_NAME>[.exe]; lo renombramos a OUT_NAME.
    built = os.path.join(ROOT, "dist", SPEC_EXE_NAME + (".exe" if IS_WIN else ""))
    if not os.path.isfile(built):
        print("ERROR: no se generó el ejecutable en dist/.")
        sys.exit(1)

    # 1) Mover el ejecutable a la raíz con nombre versionado
    print(f"  moviendo {OUT_NAME} a la raíz")
    try:
        os.replace(built, root_exe)
    except OSError as exc:
        print(f"ERROR: no se pudo mover el ejecutable: {exc}")
        sys.exit(1)

    # 2) Guardar los avisos de dependencias en debug/
    try:
        warn_src = os.path.join(ROOT, "build", SPEC_EXE_NAME,
                                f"warn-{SPEC_EXE_NAME}.txt")
        if os.path.isfile(warn_src):
            os.makedirs(DEBUG_DIR, exist_ok=True)
            shutil.copy2(warn_src,
                         os.path.join(DEBUG_DIR, f"warn-{SPEC_EXE_NAME}.txt"))
            print(f"  avisos de PyInstaller guardados en debug/"
                  f"warn-{SPEC_EXE_NAME}.txt")
        else:
            print(f"  (aviso) no se encontró warn-{SPEC_EXE_NAME}.txt de "
                  f"PyInstaller")
    except OSError as exc:
        print(f"  (aviso) no se pudo guardar el warn: {exc}")

    # 3) Borrar intermedios (build/ y dist/)
    _rmtree(os.path.join(ROOT, "build"))
    _rmtree(os.path.join(ROOT, "dist"))

    print("-" * 60)
    print("  Build OK!")
    print(f"  Ejecutable: {root_exe}")
    print("-" * 60)


if __name__ == "__main__":
    main()
