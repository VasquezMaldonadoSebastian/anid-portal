"""Exporta `outputs/fichas.json`: una ficha por territorio e institución, lista para cualquier portal.

Uso: py -3.11 scripts/exportar-fichas.py

Lee el modelo ya construido (`outputs/*.parquet`), así que no necesita los datos crudos.
`scripts/construir-modelo.py` también lo escribe al final. La portada del tablero lo consume, y
cualquier otro sitio (DataMacroSur, el portal de una universidad, un gobierno regional) puede
hacerlo sin Python: la estructura está documentada en `src/modelo/fichas.py`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from modelo.fichas import construir_fichas, escribir_fichas  # noqa: E402

SALIDA = RAIZ / "outputs"


def main() -> int:
    meta = json.loads((SALIDA / "_meta.json").read_text(encoding="utf-8"))
    fichas = construir_fichas(
        pd.read_parquet(SALIDA / "proyectos.parquet"), pd.read_parquet(SALIDA / "tasa_region.parquet"), meta
    )
    destino = escribir_fichas(fichas, SALIDA / "fichas.json")
    tipos = pd.Series([e["tipo"] for e in fichas["entidades"]]).value_counts().to_dict()
    print(f"{len(fichas['entidades'])} fichas {tipos} · {destino.stat().st_size / 1e6:.2f} MB → {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
