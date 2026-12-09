"""Fichas por entidad: series anuales listas para contar la historia de cualquier territorio o institución.

Una ficha es la misma estructura para el país, una macrozona, una región o una institución, de modo
que la portada del tablero (y cualquier otro portal que consuma `outputs/fichas.json`) pueda mostrar
cualquiera con el mismo código. Todo va por año, para que el período se elija después sin volver a
leer el hecho.

Estructura de cada entidad (claves de año como texto, por JSON):

- `y[año] = [proyectos, monto_real_millones, proyectos_con_mujer, proyectos_con_hombre]`
- `a[año] = [proyectos por área OCDE, en el orden de AREAS]`
- `g[año] = [proyectos por programa, en el orden de PROGRAMAS + "OTROS"]`
- `s[sub][año] = proyectos` — instituciones (si la entidad es un territorio) o regiones (si es una
  institución), las 15 con más proyectos desde 1982
- `t[año] = [postulaciones, adjudicadas]` — sólo territorios: las postulaciones no adjudicadas no
  traen institución, así que no existe tasa por institución (decisión D16)

**Proyecto** = par (código, año de fallo), como en todo el tablero. Los montos son reales (pesos del
año base de los deflactores) y sólo de filas con monto válido. 2026 queda fuera: no tiene IPC cerrado.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ANIO_MIN, ANIO_MAX = 1982, 2025
MIN_PROYECTOS_INSTITUCION = 15
SUBS_POR_FICHA = 15

AREAS = [
    "CIENCIAS NATURALES",
    "INGENIERIA Y TECNOLOGIA",
    "CIENCIAS MEDICAS Y DE LA SALUD",
    "CIENCIAS AGRICOLAS",
    "CIENCIAS SOCIALES",
    "HUMANIDADES",
    "MULTIDISCIPLINARIO",
]
MACROZONAS = ["NORTE", "CENTRO", "RM", "CENTRO SUR", "SUR", "AUSTRAL"]
REGIONES = [  # de norte a sur
    "ARICA Y PARINACOTA", "TARAPACA", "ANTOFAGASTA", "ATACAMA", "COQUIMBO", "VALPARAISO",
    "METROPOLITANA", "OHIGGINS", "MAULE", "NUBLE", "BIOBIO", "ARAUCANIA", "LOS RIOS",
    "LOS LAGOS", "AYSEN", "MAGALLANES",
]
N_PROGRAMAS = 10


def _por_anio(serie: pd.Series) -> dict[str, int]:
    return {str(int(a)): int(v) for a, v in serie.items() if v}


def _ficha(df: pd.DataFrame, programas: list[str], sub: str | None) -> dict:
    """Series anuales de una entidad. `df` son las filas del hecho que le pertenecen."""
    unicos = df.drop_duplicates("_par")
    proyectos = unicos.groupby("anno_fallo").size()
    monto = df.groupby("anno_fallo")["_real"].sum(min_count=1)
    mujeres = unicos[unicos["sexo"].eq("MUJER")].groupby("anno_fallo").size()
    hombres = unicos[unicos["sexo"].eq("HOMBRE")].groupby("anno_fallo").size()
    y = {}
    for anio, n in proyectos.items():
        m = monto.get(anio)
        y[str(int(anio))] = [
            int(n),
            None if m is None or pd.isna(m) else round(float(m) / 1e6),
            int(mujeres.get(anio, 0)),
            int(hombres.get(anio, 0)),
        ]

    areas = (
        unicos[unicos["area_ocde"].isin(AREAS)]
        .groupby(["anno_fallo", "area_ocde"]).size().unstack(fill_value=0)
        .reindex(columns=AREAS, fill_value=0)
    )
    progs = (
        unicos.assign(_pg=np.where(unicos["programa"].isin(programas), unicos["programa"], "OTROS"))
        .groupby(["anno_fallo", "_pg"]).size().unstack(fill_value=0)
        .reindex(columns=[*programas, "OTROS"], fill_value=0)
    )
    subs: dict[str, dict[str, int]] = {}
    if sub:
        por_sub = df.drop_duplicates([sub, "_par"])
        for clave in por_sub[sub].value_counts().head(SUBS_POR_FICHA).index:
            subs[str(clave)] = _por_anio(por_sub[por_sub[sub].eq(clave)].groupby("anno_fallo").size())
    return {
        "y": y,
        "a": {str(int(a)): [int(v) for v in fila] for a, fila in areas.iterrows()},
        "g": {str(int(a)): [int(v) for v in fila] for a, fila in progs.iterrows()},
        "s": subs,
    }


def _tasa(tasa: pd.DataFrame) -> dict[str, list[int]]:
    x = tasa.groupby("anno_fallo")[["postulaciones", "adjudicadas"]].sum()
    return {str(int(a)): [int(f.postulaciones), int(f.adjudicadas)] for a, f in x.iterrows()}


def construir_fichas(proyectos: pd.DataFrame, tasa_region: pd.DataFrame, meta: dict) -> dict:
    """Fichas del país, las macrozonas, las regiones y las instituciones con historia suficiente."""
    h = proyectos[proyectos["anno_fallo"].between(ANIO_MIN, ANIO_MAX)].copy()
    h["_par"] = h["codigo_proyecto"].astype(str) + "|" + h["anno_fallo"].astype(str)
    h["_real"] = np.where(h["monto_valido"], h["monto_clp_real"], np.nan)
    programas = h.drop_duplicates("_par")["programa"].value_counts().head(N_PROGRAMAS).index.tolist()

    region_macro = (
        h.dropna(subset=["region", "macrozona"]).groupby("region")["macrozona"]
        .agg(lambda s: s.mode().iloc[0]).to_dict()
    )
    nombres = h.groupby("institucion_clave")["institucion"].agg(lambda s: s.mode().iloc[0]).to_dict()
    por_inst = h.groupby("institucion_clave")["_par"].nunique()
    instituciones = por_inst[por_inst >= MIN_PROYECTOS_INSTITUCION].sort_values(ascending=False).index

    entidades = [{"id": "pais", "tipo": "pais", **_ficha(h, programas, "institucion_clave"), "t": _tasa(tasa_region)}]
    for m in MACROZONAS:
        entidades.append({
            "id": f"m:{m}", "tipo": "macrozona", **_ficha(h[h["macrozona"].eq(m)], programas, "institucion_clave"),
            "t": _tasa(tasa_region[tasa_region["macrozona"].eq(m)]),
            "regiones": [r for r in REGIONES if region_macro.get(r) == m],
        })
    for r in REGIONES:
        entidades.append({
            "id": f"r:{r}", "tipo": "region", **_ficha(h[h["region"].eq(r)], programas, "institucion_clave"),
            "t": _tasa(tasa_region[tasa_region["region"].eq(r)]), "padre": f"m:{region_macro.get(r, '')}",
        })
    for clave in instituciones:
        filas = h[h["institucion_clave"].eq(clave)]
        principal = filas.drop_duplicates("_par")["region"].mode()
        entidades.append({
            "id": f"i:{clave}", "tipo": "institucion", **_ficha(filas, programas, "region"), "t": None,
            "region_principal": str(principal.iloc[0]) if len(principal) else None,
        })

    citadas = {s for e in entidades if e["tipo"] != "institucion" for s in e["s"]} | set(instituciones)
    return {
        "version": 1,
        "corte": meta.get("corte", {}),
        "deflactores": meta.get("deflactores", {}),
        "anios": [ANIO_MIN, ANIO_MAX],
        "areas": AREAS,
        "programas": [*programas, "OTROS"],
        "instituciones": {k: nombres[k] for k in sorted(citadas) if k in nombres},
        "entidades": entidades,
    }


def escribir_fichas(fichas: dict, destino: Path) -> Path:
    destino.write_text(json.dumps(fichas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return destino
