"""Cálculos y frases del Explorador: funciones puras sobre las tablas del modelo (sin Streamlit).

Una sola unidad visible: **proyectos** = pares (código, año de fallo) distintos. Los totales se miden
directo sobre la selección, nunca sumando grupos (un proyecto con filas en dos regiones contaría dos
veces: es el defecto D20 corregido en la auditoría). Los montos suman filas con monto válido.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np
import pandas as pd

from tablero.relato import MACROZONA, REGION, con_articulo, mayuscula, numero, titular

ORDEN_REGIONES = [
    "ARICA Y PARINACOTA", "TARAPACA", "ANTOFAGASTA", "ATACAMA", "COQUIMBO", "VALPARAISO", "METROPOLITANA",
    "OHIGGINS", "MAULE", "NUBLE", "BIOBIO", "ARAUCANIA", "LOS RIOS", "LOS LAGOS", "AYSEN", "MAGALLANES",
]
ORDEN_MACROZONAS = ["NORTE", "CENTRO", "RM", "CENTRO SUR", "SUR", "AUSTRAL"]
ANIO_SIN_IPC = 2026
MAX_SOCIOS_POR_PROYECTO = 60  # un proyecto con más instituciones que esto no aporta pares legibles


@dataclass
class Filtros:
    macrozona: str = ""
    region: str = ""
    subdireccion: str = ""
    programa: str = ""
    desde: int = 2016
    hasta: int = 2025
    incluir_2026: bool = False
    extra: dict = field(default_factory=dict)

    @property
    def hasta_efectivo(self) -> int:
        return max(self.hasta, ANIO_SIN_IPC) if self.incluir_2026 else min(self.hasta, ANIO_SIN_IPC - 1)

    def periodo(self) -> str:
        a, b = self.desde, self.hasta_efectivo
        return str(a) if a == b else f"{a}–{b}"

    def ambito(self) -> str:
        """Con qué se compara una región: su macrozona si está elegida, si no el país."""
        return f"de la Macrozona {MACROZONA.get(self.macrozona, self.macrozona)}" if self.macrozona else "del país"


def nombre_region(clave: str) -> str:
    return REGION.get(clave, titular(str(clave)))


def con_par(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega la columna `par` (código|año), la unidad de conteo del Explorador."""
    return df.assign(par=df["codigo_proyecto"].astype(str) + "|" + df["anno_fallo"].astype(str))


def filtrar(df: pd.DataFrame, f: Filtros, *, territorio: bool = True, anios: bool = True) -> pd.DataFrame:
    """Filas que pasan los filtros. Sin `territorio`, ignora macrozona y región; sin `anios`, el período
    (pero respeta que 2026 venga apagado)."""
    m = pd.Series(True, index=df.index)
    if anios:
        m &= df["anno_fallo"].between(f.desde, f.hasta_efectivo)
    elif not f.incluir_2026:
        m &= df["anno_fallo"].le(ANIO_SIN_IPC - 1)
    if f.subdireccion and "subdireccion" in df:
        m &= df["subdireccion"].eq(f.subdireccion)
    if f.programa and "programa" in df:
        m &= df["programa"].eq(f.programa)
    if territorio:
        if f.macrozona and "macrozona" in df:
            m &= df["macrozona"].eq(f.macrozona)
        if f.region and "region" in df:
            m &= df["region"].eq(f.region)
    return df[m]


def _montos(df: pd.DataFrame) -> tuple[float | None, float | None]:
    validos = df[df["monto_valido"]]
    nominal = float(validos["monto_clp"].sum(min_count=1)) if len(validos) else None
    real = float(validos["monto_clp_real"].sum(min_count=1)) if len(validos) else None
    return (None if nominal != nominal else nominal), (None if real != real else real)


@dataclass
class Cifras:
    proyectos: int
    nominal: float | None  # pesos
    real: float | None  # pesos del año base
    instituciones: int
    filas_2026: int  # filas con fallo 2026 que quedan fuera por defecto


def cifras(seleccion: pd.DataFrame, con_2026: pd.DataFrame | None = None) -> Cifras:
    """`con_2026`: la misma selección con 2026 incluido, para contar las filas que quedan fuera."""
    nominal, real = _montos(seleccion)
    fuera = int(con_2026["anno_fallo"].eq(ANIO_SIN_IPC).sum()) if con_2026 is not None else 0
    return Cifras(int(seleccion["par"].nunique()), nominal, real, int(seleccion["institucion_clave"].nunique()), fuera)


def _por(df: pd.DataFrame, clave: str) -> pd.DataFrame:
    """Proyectos, montos nominal y real por grupo (sin búsqueda por etiqueta tras el groupby: regla R9)."""
    if df.empty:
        return pd.DataFrame(columns=[clave, "proyectos", "nominal", "real"])
    validos = df[df["monto_valido"]]
    claves = pd.unique(df[clave].dropna())
    proyectos = df.groupby(clave)["par"].nunique()
    nominal = validos.groupby(clave)["monto_clp"].sum(min_count=1)
    real = validos.groupby(clave)["monto_clp_real"].sum(min_count=1)
    return pd.DataFrame({
        clave: claves,
        "proyectos": [int(proyectos.get(k, 0)) for k in claves],
        "nominal": [float(nominal.get(k, np.nan)) for k in claves],
        "real": [float(real.get(k, np.nan)) for k in claves],
    })


# ---------------------------------------------------------------- territorio


def por_region(base: pd.DataFrame) -> pd.DataFrame:
    """Regiones de la base (ya filtrada sin territorio, o por macrozona), de norte a sur, con su %."""
    t = _por(base, "region")
    total = int(base["par"].nunique()) if len(base) else 0
    t["pct"] = 100 * t["proyectos"] / total if total else 0.0
    t["macrozona"] = [base.loc[base["region"].eq(r), "macrozona"].mode().iloc[0] if (base["region"] == r).any() else "" for r in t["region"]]
    orden = {r: i for i, r in enumerate(ORDEN_REGIONES)}
    t["_orden"] = [orden.get(r, 100 + i) for i, r in enumerate(t["region"])]
    return t.sort_values("_orden").drop(columns="_orden").reset_index(drop=True)


def por_macrozona(base: pd.DataFrame) -> pd.DataFrame:
    t = _por(base, "macrozona")
    t = t[t["macrozona"].isin(ORDEN_MACROZONAS)]
    orden = {m: i for i, m in enumerate(ORDEN_MACROZONAS)}
    return t.assign(_o=t["macrozona"].map(orden)).sort_values("_o").drop(columns="_o").reset_index(drop=True)


def titulo_territorio(regiones: pd.DataFrame, f: Filtros) -> str:
    if regiones.empty or not regiones["proyectos"].sum():
        return "Sin proyectos con estos filtros."
    if f.region:
        fila = regiones[regiones["region"].eq(f.region)]
        if fila.empty:
            return "Sin proyectos en la región elegida con estos filtros."
        r = fila.iloc[0]
        return (
            f"{nombre_region(f.region)} ejecutó {numero(r['proyectos'])} proyectos en {f.periodo()}: "
            f"el {numero(r['pct'], 1)}% {f.ambito()} con estos filtros."
        )
    orden = regiones[regiones["region"].isin(ORDEN_REGIONES)].sort_values("proyectos", ascending=False)
    if orden.empty:
        return "Sin proyectos en regiones con estos filtros."
    a = orden.iloc[0]
    texto = f"{nombre_region(a['region'])} ejecuta el {numero(a['pct'])}% de los proyectos {f.ambito()} en {f.periodo()}"
    if len(orden) > 1:
        b = orden.iloc[1]
        texto += f", seguida de {nombre_region(b['region'])} ({numero(b['pct'])}%)"
    return texto + "."


# ---------------------------------------------------------------- instituciones


def por_institucion(seleccion: pd.DataFrame) -> pd.DataFrame:
    t = _por(seleccion, "institucion_clave")
    nombres = seleccion.groupby("institucion_clave")["institucion"].agg(lambda s: s.mode().iloc[0])
    total = int(seleccion["par"].nunique()) if len(seleccion) else 0
    t["institucion"] = [titular(str(nombres.get(k, k))) for k in t["institucion_clave"]]
    t["pct"] = 100 * t["proyectos"] / total if total else 0.0
    return t.sort_values(["proyectos", "institucion"], ascending=[False, True]).reset_index(drop=True)


def titulo_instituciones(inst: pd.DataFrame, total: int) -> str:
    if inst.empty or not total:
        return "Sin proyectos con estos filtros."
    top5 = 100 * inst.head(5)["proyectos"].sum() / total
    texto = f"{mayuscula(con_articulo(inst.iloc[0]['institucion']))} ejecuta el {numero(inst.iloc[0]['pct'])}% de los proyectos"
    if len(inst) > 5:
        texto += f"; las cinco instituciones con más proyectos suman el {numero(top5)}%"
    return texto + "."


# ---------------------------------------------------------------- evolución


def por_anio(sin_anios: pd.DataFrame, desde: int, hasta: int) -> pd.DataFrame:
    t = _por(sin_anios, "anno_fallo").rename(columns={"anno_fallo": "anio"})
    anios = pd.DataFrame({"anio": range(desde, hasta + 1)})
    t = anios.merge(t, on="anio", how="left")
    t["proyectos"] = t["proyectos"].fillna(0).astype(int)
    return t


def titulo_evolucion(serie: pd.DataFrame, f: Filtros) -> str:
    tramo = serie[serie["anio"].between(f.desde, f.hasta_efectivo)]
    if tramo.empty or not tramo["proyectos"].sum():
        return "Sin proyectos con estos filtros."
    pico = tramo.loc[tramo["proyectos"].idxmax()]
    promedio = tramo["proyectos"].mean()
    return (
        f"Entre {f.desde} y {f.hasta_efectivo} se adjudicaron en promedio {numero(promedio, 1 if promedio < 10 else 0)} "
        f"proyectos al año; el año con más fue {int(pico['anio'])} ({numero(pico['proyectos'])})."
    )


# ---------------------------------------------------------------- colaboración


def pares_por_anio(colaboracion: pd.DataFrame) -> pd.DataFrame:
    """Pares de instituciones que coinciden en un proyecto, por año (proyectos de 2 a 60 socios)."""
    filas: dict[tuple[str, str, int], int] = {}
    for (_, anio), grupo in colaboracion.groupby(["codigo_proyecto", "anno_fallo"], sort=False):
        socios = sorted(set(grupo["institucion_clave"].dropna()))
        if not 2 <= len(socios) <= MAX_SOCIOS_POR_PROYECTO:
            continue
        for a, b in combinations(socios, 2):
            filas[(a, b, int(anio))] = filas.get((a, b, int(anio)), 0) + 1
    return pd.DataFrame([(a, b, y, n) for (a, b, y), n in filas.items()], columns=["a", "b", "anio", "proyectos"])


def pares_en(pares: pd.DataFrame, desde: int, hasta: int) -> pd.DataFrame:
    tramo = pares[pares["anio"].between(desde, hasta)]
    if tramo.empty:
        return pd.DataFrame(columns=["a", "b", "proyectos"])
    return tramo.groupby(["a", "b"], as_index=False)["proyectos"].sum().sort_values("proyectos", ascending=False, kind="stable")


def socios(pares: pd.DataFrame) -> pd.DataFrame:
    """Cuántas instituciones distintas comparten al menos un proyecto con cada una."""
    if pares.empty:
        return pd.DataFrame(columns=["clave", "socios"])
    largo = pd.concat([pares["a"], pares["b"]])
    return largo.value_counts().rename_axis("clave").reset_index(name="socios")


def titulo_colaboracion(pares: pd.DataFrame, nombres: dict, f: Filtros) -> str:
    if pares.empty:
        return "Sin colaboraciones entre instituciones en el período."
    p = pares.iloc[0]
    a, b = titular(nombres.get(p["a"], p["a"])), titular(nombres.get(p["b"], p["b"]))
    return f"{mayuscula(con_articulo(a))} y {con_articulo(b)} son el par con más proyectos en común en {f.periodo()} ({numero(p['proyectos'])})."


# ---------------------------------------------------------------- postulaciones


def postulaciones_de_proyectos(postulaciones: pd.DataFrame) -> pd.DataFrame:
    return postulaciones[~postulaciones["es_capital_humano"]]


def tasa(df: pd.DataFrame) -> dict | None:
    n = len(df)
    return {"postulaciones": n, "adjudicadas": int(df["adjudicado"].sum()), "tasa": 100 * float(df["adjudicado"].mean())} if n else None


def tasa_por(df: pd.DataFrame, clave: str, minimo: int = 10) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[clave, "postulaciones", "adjudicadas", "tasa"])
    g = df.groupby(clave)["adjudicado"].agg(["size", "sum"]).reset_index()
    g.columns = [clave, "postulaciones", "adjudicadas"]
    g = g[g["postulaciones"] >= minimo]
    return g.assign(tasa=100 * g["adjudicadas"] / g["postulaciones"])


def titulo_postulaciones(t: dict | None, f: Filtros) -> str:
    if not t:
        return "ANID publica postulaciones desde 2016: elige un período que llegue a esos años."
    return (
        f"De {numero(t['postulaciones'])} postulaciones a proyectos entre {max(f.desde, 2016)} y "
        f"{min(f.hasta_efectivo, 2025)}, se adjudicaron {numero(t['adjudicadas'])}: {numero(t['tasa'], 1)} de cada 100."
    )


# ---------------------------------------------------------------- formato de montos


def mil_millones(pesos: float | None, decimales: int | None = None) -> str:
    """$ en miles de millones o billones, con la unidad escrita."""
    if pesos is None or pesos != pesos:
        return "—"
    if abs(pesos) >= 1e12:
        return f"${numero(pesos / 1e12, 2)} billones"
    v = pesos / 1e9
    return f"${numero(v, decimales if decimales is not None else (0 if abs(v) >= 100 else 1))} mil millones"
