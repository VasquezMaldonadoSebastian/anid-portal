"""Qué cambió ANID entre dos cortes: filas que entran, salen y montos corregidos.

Uso:
    py -3.11 scripts/comparar-cortes.py                 # outputs/ actual contra el último commit
    py -3.11 scripts/comparar-cortes.py --antes v0.5.0  # contra cualquier revisión de git
    py -3.11 scripts/comparar-cortes.py --antes ruta/proyectos.parquet

Escribe `docs/evidencia/cambios-corte.md`. Es el paso que va entre «ANID publicó» y «actualizo
las cifras del corte»: si `pytest -m corte` o `scripts/validar-modelo.py` marcan un desvío, este
informe dice qué filas lo explican. Un desvío que este informe no explica es un bug del pipeline.

Compara el hecho del modelo (`outputs/proyectos.parquet`), no el crudo: así el informe habla en
pesos y regiones ya homologados.
"""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
HECHO = RAIZ / "outputs" / "proyectos.parquet"
META = RAIZ / "outputs" / "_meta.json"
DESTINO = RAIZ / "docs" / "evidencia" / "cambios-corte.md"
LLAVE = ["codigo_proyecto", "anno_fallo", "institucion_clave"]


def leer_revision(revision: str, ruta: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"{revision}:{ruta}"], cwd=RAIZ, capture_output=True, check=True
    ).stdout


def cargar_antes(antes: str) -> tuple[pd.DataFrame, dict]:
    ruta = Path(antes)
    if ruta.exists():
        meta = ruta.with_name("_meta.json")
        return pd.read_parquet(ruta), json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    hecho = pd.read_parquet(io.BytesIO(leer_revision(antes, "outputs/proyectos.parquet")))
    try:
        meta = json.loads(leer_revision(antes, "outputs/_meta.json").decode("utf-8"))
    except subprocess.CalledProcessError:
        meta = {}
    return hecho, meta


def millones(x: float) -> str:
    return f"{x / 1e6:,.1f}".replace(",", "_").replace(".", ",").replace("_", ".")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--antes", default="HEAD", help="revisión de git o ruta a un proyectos.parquet")
    parser.add_argument("--top", type=int, default=15, help="cuántos cambios de monto listar")
    args = parser.parse_args()

    antes, meta_antes = cargar_antes(args.antes)
    despues = pd.read_parquet(HECHO)
    meta_despues = json.loads(META.read_text(encoding="utf-8"))

    # 161 filas comparten la llave (códigos repetidos con contenido distinto, regla R1): se numeran
    # dentro de cada llave en el orden del archivo para no cruzarlas entre sí.
    for tabla in (antes, despues):
        tabla["_orden"] = tabla.groupby(LLAVE).cumcount()
    cruce = antes.merge(despues, on=[*LLAVE, "_orden"], how="outer", suffixes=("_antes", "_despues"), indicator=True)
    salen = cruce[cruce["_merge"].eq("left_only")]
    entran = cruce[cruce["_merge"].eq("right_only")]
    ambos = cruce[cruce["_merge"].eq("both")]
    cambia_monto = ambos[ambos["monto_clp_antes"].fillna(-1) != ambos["monto_clp_despues"].fillna(-1)].copy()
    cambia_monto["diferencia"] = cambia_monto["monto_clp_despues"].fillna(0) - cambia_monto["monto_clp_antes"].fillna(0)
    cambia_region = ambos[ambos["region_antes"].fillna("") != ambos["region_despues"].fillna("")]

    total_antes = float(antes.loc[antes["monto_valido"], "monto_clp"].sum())
    total_despues = float(despues.loc[despues["monto_valido"], "monto_clp"].sum())

    por_region = (
        pd.concat(
            [
                antes[antes["monto_valido"]].groupby("region")["monto_clp"].sum().rename("antes"),
                despues[despues["monto_valido"]].groupby("region")["monto_clp"].sum().rename("despues"),
            ],
            axis=1,
        )
        .fillna(0)
        .assign(diferencia=lambda t: t["despues"] - t["antes"])
    )
    por_region = por_region[por_region["diferencia"].abs() >= 500_000].sort_values("diferencia")

    corte = lambda m: (m.get("corte") or {}).get("fecha", "sin fecha")  # noqa: E731
    lineas = [
        "# Cambios entre cortes de ANID",
        "",
        f"**Antes:** `{args.antes}` · corte {corte(meta_antes)} · {len(antes):,} filas  ".replace(",", "."),
        f"**Después:** `outputs/` · corte {corte(meta_despues)} · {len(despues):,} filas".replace(",", "."),
        "",
        "Generado por `scripts/comparar-cortes.py`. La llave de comparación es (código, año de fallo,",
        "institución, n.º de repetición): un proyecto que cambia de institución aparece como una fila que sale y otra que entra.",
        "",
        "## Resumen",
        "",
        "| Cambio | Filas |",
        "|---|---|",
        f"| Filas que salen | {len(salen)} |",
        f"| Filas que entran | {len(entran)} |",
        f"| Filas con monto distinto | {len(cambia_monto)} |",
        f"| Filas con región distinta | {len(cambia_region)} |",
        "",
        f"Monto nominal del país: ${millones(total_antes)} → ${millones(total_despues)} millones "
        f"(**{'+' if total_despues >= total_antes else ''}{millones(total_despues - total_antes)} millones**).",
        "",
    ]
    if len(por_region):
        lineas += ["## Monto nominal por región (sólo regiones que cambian)", "", "| Región | Diferencia (millones) |", "|---|---|"]
        lineas += [f"| {r} | {millones(d)} |" for r, d in por_region["diferencia"].items()]
        lineas.append("")
    if len(cambia_monto):
        top = cambia_monto.reindex(cambia_monto["diferencia"].abs().sort_values(ascending=False).index).head(args.top)
        lineas += [
            f"## Los {len(top)} cambios de monto más grandes",
            "",
            "| Código | Año | Instrumento | Región | Antes (millones) | Después (millones) |",
            "|---|---|---|---|---|---|",
        ]
        for f in top.itertuples():
            lineas.append(
                f"| {f.codigo_proyecto} | {f.anno_fallo} | {f.instrumento_antes} | {f.region_antes} | "
                f"{millones(f.monto_clp_antes or 0)} | {millones(f.monto_clp_despues or 0)} |"
            )
        lineas.append("")
    for titulo, tabla, sufijo in (("Filas que salen", salen, "_antes"), ("Filas que entran", entran, "_despues")):
        if len(tabla):
            lineas += [f"## {titulo}", "", "| Código | Año | Instrumento | Región | Monto (millones) |", "|---|---|---|---|---|"]
            for f in tabla.head(args.top).itertuples():
                g = lambda c: getattr(f, c + sufijo)  # noqa: E731
                lineas.append(f"| {f.codigo_proyecto} | {f.anno_fallo} | {g('instrumento')} | {g('region')} | {millones(g('monto_clp') or 0)} |")
            lineas.append("")
    lineas += [
        "## Qué hacer con esto",
        "",
        "1. Si los cambios se explican (ANID corrigió o agregó datos), actualizar las cifras de los tests",
        "   marcados `corte` (lista en `tests/conftest.py`) y las de `scripts/validar-modelo.py`.",
        "2. Si hay un desvío en `pytest -m corte` o en el validador que este informe NO explica, es un",
        "   problema del pipeline: no se actualiza la cifra, se investiga.",
    ]

    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(
        f"salen {len(salen)} · entran {len(entran)} · montos distintos {len(cambia_monto)} · "
        f"regiones distintas {len(cambia_region)} · neto {millones(total_despues - total_antes)} millones"
    )
    print(f"escrito {DESTINO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
