"""Publica en `master` sólo lo necesario para ejecutar el tablero.

Uso (desde la rama `pipeline`, con el árbol limpio):
    py -3.11 scripts/publicar-tablero.py                      # deja el commit en master local
    py -3.11 scripts/publicar-tablero.py --rama publicar-x    # o en una rama nueva creada desde master
    git push origin master                                    # y Streamlit Cloud redespliega

`master` es la vitrina: el tablero, los datos procesados que lee, el README del portafolio, las capturas y
la licencia. Todo lo demás (homologación, modelo, scripts, tests, documentación y evidencia) vive en esta
rama `pipeline`. El script deja `master` EXACTAMENTE igual a la lista de abajo: lo que no está en ella se
borra de `master`, así nada viejo queda colgando.

Trabaja en un `git worktree` temporal: no toca la carpeta de trabajo de `pipeline`.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# (origen en pipeline, destino en master)
PUBLICAR: list[tuple[str, str]] = [
    ("src/tablero/app.py", "src/tablero/app.py"),
    ("src/tablero/datos.py", "src/tablero/datos.py"),
    ("src/tablero/estilo.py", "src/tablero/estilo.py"),
    ("src/tablero/relato.py", "src/tablero/relato.py"),
    ("src/tablero/explorar.py", "src/tablero/explorar.py"),
    ("src/tablero/graficos.py", "src/tablero/graficos.py"),
    ("src/tablero/paginas/ficha.py", "src/tablero/paginas/ficha.py"),
    ("src/tablero/paginas/explorador.py", "src/tablero/paginas/explorador.py"),
    # sólo las tablas que el tablero lee (ver datos.cargar en las páginas)
    ("outputs/proyectos.parquet", "outputs/proyectos.parquet"),
    ("outputs/colaboracion.parquet", "outputs/colaboracion.parquet"),
    ("outputs/postulaciones.parquet", "outputs/postulaciones.parquet"),
    ("outputs/_meta.json", "outputs/_meta.json"),
    ("outputs/fichas.json", "outputs/fichas.json"),
    (".streamlit/config.toml", ".streamlit/config.toml"),
    ("LICENSE", "LICENSE"),
    ("publicacion/README.md", "README.md"),
    ("publicacion/requirements.txt", "requirements.txt"),
    ("publicacion/gitignore", ".gitignore"),
    ("publicacion/capturas/ficha.png", "capturas/ficha.png"),
    ("publicacion/capturas/explorador.png", "capturas/explorador.png"),
]


def git(*args: str, cwd: Path = RAIZ) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rama", default="master", help="rama donde queda el commit (por defecto master)")
    parser.add_argument("--desde", default="master", help="si --rama no existe, se crea desde ésta")
    args = parser.parse_args()

    faltan = [o for o, _ in PUBLICAR if not (RAIZ / o).exists()]
    if faltan:
        print("Faltan archivos para publicar:", *faltan, sep="\n  ")
        return 1
    if git("status", "--porcelain"):
        print("Hay cambios sin commitear en pipeline: commitea antes de publicar.")
        return 1
    origen = git("rev-parse", "--short", "HEAD")
    rama_actual = git("rev-parse", "--abbrev-ref", "HEAD")
    if rama_actual == args.rama:
        print(f"Estás en {args.rama}: publica desde la rama pipeline.")
        return 1

    carpeta = Path(tempfile.mkdtemp(prefix="publicar-anid-"))
    existe = bool(git("branch", "--list", args.rama))
    try:
        if existe:
            git("worktree", "add", str(carpeta), args.rama)
        else:
            git("worktree", "add", "-b", args.rama, str(carpeta), args.desde)
        git("rm", "-r", "-q", "--ignore-unmatch", ".", cwd=carpeta)
        for o, d in PUBLICAR:
            destino = carpeta / d
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(RAIZ / o, destino)
        git("add", "-A", cwd=carpeta)
        if not git("status", "--porcelain", cwd=carpeta):
            print(f"{args.rama} ya está al día con pipeline ({origen}): no hay nada que publicar.")
            return 0
        resumen = git("diff", "--cached", "--stat", cwd=carpeta).splitlines()[-1]
        git("commit", "-q", "-m", f"publicar tablero desde pipeline {origen}", cwd=carpeta)
        print(f"Publicado en {args.rama}: {resumen}")
        print(f"Revisa y sube con:  git push origin {args.rama}")
        return 0
    finally:
        git("worktree", "remove", "--force", str(carpeta))


if __name__ == "__main__":
    sys.exit(main())
