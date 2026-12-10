"""Carga del modelo curado para las páginas del tablero.

El tablero NO lee los CSV crudos: consume `outputs/` (Fase 2). Si falta, el error dice qué
comando correr. Los cálculos de cada página viven en `explorar.py` (Explorador) y `relato.py` (Ficha).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "outputs"
TABLAS = (
    "proyectos",
    "colaboracion",
    "postulaciones",
    "becas",
    "dim_institucion",
    "agg_region",
    "agg_institucion",
    "agg_programa",
    "tasa_region",
)


class ModeloAusente(RuntimeError):
    """El modelo curado no está en disco."""


@st.cache_data(show_spinner="Cargando el modelo curado…")
def cargar(nombre: str) -> pd.DataFrame:
    archivo = SALIDA / f"{nombre}.parquet"
    if not archivo.exists():
        raise ModeloAusente(
            f"Falta {archivo}. Correr: py -3.11 scripts/construir-modelo.py (después de "
            "bash scripts/refrescar-corte.sh si tampoco están los datos crudos)."
        )
    return pd.read_parquet(archivo)


@st.cache_data
def cargar_meta() -> dict:
    archivo = SALIDA / "_meta.json"
    if not archivo.exists():
        raise ModeloAusente(f"Falta {archivo}. Correr: py -3.11 scripts/construir-modelo.py")
    return json.loads(archivo.read_text(encoding="utf-8"))


def medida_global(df: pd.DataFrame, medida: str) -> int:
    """La medida sobre TODA la selección, medida directamente (no sumada desde los grupos).

    Un proyecto puede tener filas en más de una región o macrozona: sumar los `nunique` de cada
    grupo cuenta dos veces el mismo par código · año (defecto D20). Los grupos reparten, no totalizan.
    """
    if medida == "filas":
        return int(len(df))
    if medida == "codigos":
        return int(df["codigo_proyecto"].nunique())
    return int((df["codigo_proyecto"].astype(str) + "|" + df["anno_fallo"].astype(str)).nunique())
