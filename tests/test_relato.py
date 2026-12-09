"""Fichas y relato: cada cifra de la portada se reproduce directo desde el modelo (`outputs/`).

Son reglas, no cifras de un corte: comparan `fichas.json` contra `proyectos.parquet` y
`tasa_region.parquet` del mismo corte, así que siguen verdes cuando ANID publica.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from tablero import relato as R

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"


@pytest.fixture(scope="module")
def F() -> R.Fichas:
    archivo = SALIDA / "fichas.json"
    if not archivo.exists():
        pytest.skip("falta outputs/fichas.json · correr py -3.11 scripts/exportar-fichas.py")
    return R.Fichas(json.loads(archivo.read_text(encoding="utf-8")))


@pytest.fixture(scope="module")
def hecho() -> pd.DataFrame:
    h = pd.read_parquet(SALIDA / "proyectos.parquet")
    h = h[h["anno_fallo"].between(1982, 2025)].copy()
    h["par"] = h["codigo_proyecto"].astype(str) + "|" + h["anno_fallo"].astype(str)
    return h


def _pares(df: pd.DataFrame, a: int, b: int) -> int:
    return int(df.loc[df["anno_fallo"].between(a, b), "par"].nunique())


# ---------------------------------------------------------------- las fichas cuadran con el hecho


@pytest.mark.parametrize(("a", "b"), [(2016, 2025), (1982, 2025), (2000, 2005)])
def test_proyectos_del_pais(F, hecho, a, b):
    assert F.proyectos("pais", a, b) == _pares(hecho, a, b)


@pytest.mark.parametrize("region", ["METROPOLITANA", "ARAUCANIA", "ANTOFAGASTA", "MAGALLANES"])
def test_proyectos_por_region(F, hecho, region):
    assert F.proyectos(f"r:{region}", 2016, 2025) == _pares(hecho[hecho["region"].eq(region)], 2016, 2025)


def test_proyectos_por_macrozona(F, hecho):
    for m in ("NORTE", "SUR", "RM"):
        assert F.proyectos(f"m:{m}", 2010, 2025) == _pares(hecho[hecho["macrozona"].eq(m)], 2010, 2025)


def test_proyectos_de_una_institucion(F, hecho):
    clave = hecho.loc[hecho["institucion"].eq("UNIVERSIDAD DE LA FRONTERA"), "institucion_clave"].mode().iloc[0]
    assert F.proyectos(f"i:{clave}", 2016, 2025) == _pares(hecho[hecho["institucion_clave"].eq(clave)], 2016, 2025)


def test_monto_real_del_pais_en_millones(F, hecho):
    filas = hecho[hecho["monto_valido"] & hecho["anno_fallo"].between(2016, 2025)]
    esperado = filas.groupby("anno_fallo")["monto_clp_real"].sum().div(1e6).round().sum()
    assert F.monto("pais", 2016, 2025) == pytest.approx(esperado)


def test_tasa_del_pais_es_la_de_tasa_region(F):
    t = pd.read_parquet(SALIDA / "tasa_region.parquet")
    t = t[t["anno_fallo"].between(2016, 2025)]
    tasa = F.tasa("pais", 2016, 2025)
    assert tasa["postulaciones"] == int(t["postulaciones"].sum())
    assert tasa["adjudicadas"] == int(t["adjudicadas"].sum())


def test_las_instituciones_no_tienen_tasa(F):
    inst = F.ids("institucion")[0]
    assert F.tasa(inst, 2016, 2025) is None
    assert "sólo existe para territorios" in R.titulo_tasa(F, inst, "pais", 2016, 2025)


def test_participacion_del_pais_es_100(F):
    assert F.participacion("pais", 2016, 2025) == pytest.approx(100)


def test_hay_ficha_para_cada_region_y_macrozona(F):
    assert len(F.ids("region")) == 16
    assert len(F.ids("macrozona")) == 6


# ---------------------------------------------------------------- reglas del relato


def test_periodo_anterior_de_igual_duracion():
    assert R.previo(2016, 2025, 1982) == (2006, 2015)
    assert R.previo(2025, 2025, 1982) == (2024, 2024)
    assert R.previo(1982, 2025, 1982) is None  # no cabe: no se inventa


def test_formato_chileno():
    assert R.numero(19493) == "19.493"
    assert R.numero(5.484, 1) == "5,5"
    assert R.numero(None) == "—"


def test_nombres_legibles():
    assert R.titular("UNIVERSIDAD CATOLICA DE TEMUCO") == "Universidad Católica de Temuco"
    assert R.titular("UNIVERSIDAD DE LA FRONTERA") == "Universidad de La Frontera"
    assert R.titular("INSTITUTO DE INVESTIGACIONES AGROPECUARIAS (INIA)") == "Instituto de Investigaciones Agropecuarias (INIA)"
    assert R.con_articulo("Universidad de Chile") == "la Universidad de Chile"
    assert R.con_articulo("Centro de Estudios Científicos") == "el Centro de Estudios Científicos"


def test_el_resumen_lleva_las_cifras_de_la_ficha(F):
    c = R.cifras(F, "r:ARAUCANIA", 2016, 2025)
    texto = R.resumen(F, "r:ARAUCANIA", 2016, 2025)
    assert R.numero(c.proyectos) in texto
    assert f"{R.numero(c.participacion, 1)}%" in texto
    assert texto.startswith("Entre 2016 y 2025, La Araucanía ejecutó")


def test_el_pais_no_se_compara_consigo_mismo(F):
    assert "del total nacional" not in R.resumen(F, "pais", 2016, 2025)


def test_la_frase_de_areas_usa_la_mayor_diferencia(F):
    filas = R.filas_areas(F, "r:ARAUCANIA", "pais", 2016, 2025)
    mayor = max(filas, key=lambda f: f["valor"] - f["referencia"])
    assert R.titulo_areas(F, "r:ARAUCANIA", "pais", 2016, 2025).startswith(mayor["area"])


def test_las_frases_no_juzgan(F):
    """Tono descriptivo: ninguna frase califica (mejor, peor, rezago, concentra demasiado…)."""
    prohibidas = ("mejor", "peor", "rezag", "demasiad", "insuficiente", "excelente", "fracas")
    for ident in ("pais", "r:METROPOLITANA", "r:ARAUCANIA", "m:NORTE", F.ids("institucion")[0]):
        ref = None if ident == "pais" else "pais"
        frases = [
            R.resumen(F, ident, 2016, 2025), R.titulo_evolucion(F, ident, 2016, 2025),
            R.titulo_areas(F, ident, ref, 2016, 2025), R.titulo_programas(F, ident, ref, 2016, 2025),
            R.titulo_quien(F, ident, 2016, 2025), R.titulo_mujeres(F, ident, ref, 2016, 2025),
            R.titulo_tasa(F, ident, ref, 2016, 2025),
        ]
        for frase in frases:
            assert not any(p in frase.lower() for p in prohibidas), frase
