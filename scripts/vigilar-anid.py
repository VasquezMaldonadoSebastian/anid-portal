"""¿Publicó ANID algo después de nuestro corte?

Uso: py -3.11 scripts/vigilar-anid.py [--informe ruta.md]

Compara la fecha del último commit de cada repositorio de ANID-GITHUB con la publicación que
entró a nuestro corte (`config/corte-anid.json`, que escribe `scripts/manifiesto.py`). Sólo usa
la biblioteca estándar, para correr igual en la tarea semanal de GitHub y en un equipo cualquiera.
Si existe GITHUB_TOKEN lo usa (evita el límite de consultas anónimas a la API).

Sale con código 0 siempre que pueda consultar; escribe `hay_novedades=true|false` en
$GITHUB_OUTPUT cuando corre en GitHub Actions.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CORTE = RAIZ / "config" / "corte-anid.json"
API = "https://api.github.com/repos/ANID-GITHUB/{repo}/commits?per_page=1"


def ultimo_commit(repo: str) -> tuple[str, str]:
    pedido = urllib.request.Request(API.format(repo=repo), headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        pedido.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(pedido, timeout=30) as respuesta:  # noqa: S310 - URL fija de la API de GitHub
        commit = json.load(respuesta)[0]
    return commit["commit"]["committer"]["date"], commit["commit"]["message"].strip().splitlines()[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--informe", type=Path, help="escribe el detalle en Markdown (cuerpo del issue)")
    args = parser.parse_args()

    corte = json.loads(CORTE.read_text(encoding="utf-8"))
    novedades = []
    for repo, nuestra in corte["repos"].items():
        fecha, mensaje = ultimo_commit(repo)
        publicada = datetime.fromisoformat(fecha.replace("Z", "+00:00"))
        tenemos = datetime.fromisoformat(nuestra) if nuestra else None
        nueva = tenemos is None or publicada > tenemos
        print(f"{'NUEVO' if nueva else 'igual'}  {repo}: ANID {publicada:%Y-%m-%d} · corte {tenemos:%Y-%m-%d}" if tenemos else f"NUEVO  {repo}")
        if nueva:
            novedades.append((repo, publicada, tenemos, mensaje))

    if args.informe:
        lineas = [
            f"Nuestro corte se descargó el {corte['descargado'][:10]}. Desde entonces ANID publicó en:",
            "",
            "| Repositorio | En nuestro corte | Última publicación | Mensaje de ANID |",
            "|---|---|---|---|",
        ]
        lineas += [
            f"| [`{r}`](https://github.com/ANID-GITHUB/{r}/commits) | {t:%Y-%m-%d} | {p:%Y-%m-%d} | {m} |"
            for r, p, t, m in novedades
        ]
        lineas += [
            "",
            "**Para traer el corte nuevo:**",
            "",
            "```bash",
            "bash scripts/refrescar-corte.sh          # descarga + manifiesto + config/corte-anid.json",
            "py -3.11 scripts/construir-modelo.py      # regenera outputs/",
            "py -3.11 scripts/comparar-cortes.py       # qué cambió, fila por fila",
            "py -3.11 -m pytest -m corte               # qué cifras del acta del corte se movieron",
            "py -3.11 scripts/validar-modelo.py",
            "```",
            "",
            "Si los cambios se explican, actualizar las cifras marcadas `corte`, commitear `outputs/` y cerrar este issue.",
        ]
        args.informe.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"hay_novedades={'true' if novedades else 'false'}\n")
    print(f"\n{len(novedades)} repositorio(s) con publicaciones posteriores al corte.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
