"""Cálculos del Explorador contra el modelo: totales exactos, repartos que cuadran y frases sin calificativos."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from tablero import explorar as X

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "outputs"


@pytest.fixture(scope="module")
def hecho() -> pd.DataFrame:
    if not (SALIDA / "proyectos.parquet").exists():
        pytest.skip("falta outputs/")
    return X.con_par(pd.read_parquet(SALIDA / "proyectos.parquet"))


def test_filtros_por_defecto_dejan_fuera_2026(hecho):
    sel = X.filtrar(hecho, X.Filtros())
    assert sel["anno_fallo"].between(2016, 2025).all()
    assert X.Filtros(incluir_2026=True).hasta_efectivo == 2026


def test_el_total_se_mide_directo(hecho):
    sel = X.filtrar(hecho, X.Filtros())
    assert X.cifras(sel).proyectos == sel["par"].nunique()


def test_el_reparto_por_region_no_baja_del_total(hecho):
    """Las regiones reparten (un par en dos regiones cuenta en ambas) pero nunca suman menos que el total."""
    base = X.filtrar(hecho, X.Filtros(), territorio=False)
    assert X.por_region(base)["proyectos"].sum() >= base["par"].nunique()


def test_los_montos_suman_el_hecho(hecho):
    sel = X.filtrar(hecho, X.Filtros())
    regiones = X.por_region(sel)
    validos = sel[sel["monto_valido"]]
    assert regiones["nominal"].sum() == pytest.approx(validos["monto_clp"].sum())


def test_regiones_de_norte_a_sur(hecho):
    orden = list(X.por_region(X.filtrar(hecho, X.Filtros(), territorio=False))["region"])
    propias = [r for r in orden if r in X.ORDEN_REGIONES]
    assert propias == [r for r in X.ORDEN_REGIONES if r in propias]


def test_las_filas_2026_se_cuentan_aparte(hecho):
    f = X.Filtros()
    c = X.cifras(X.filtrar(hecho, f), X.filtrar(hecho, X.Filtros(incluir_2026=True)))
    assert c.filas_2026 == int(hecho["anno_fallo"].eq(2026).sum())


def test_pares_de_colaboracion():
    co = pd.DataFrame({
        "codigo_proyecto": ["A", "A", "A", "B", "B", "C"],
        "anno_fallo": [2020, 2020, 2020, 2021, 2021, 2021],
        "institucion_clave": ["x", "y", "z", "x", "y", "x"],
    })
    pares = X.pares_en(X.pares_por_anio(co), 2020, 2021)
    assert pares.iloc[0][["a", "b", "proyectos"]].tolist() == ["x", "y", 2]
    assert dict(zip(X.socios(pares)["clave"], X.socios(pares)["socios"])) == {"x": 2, "y": 2, "z": 2}


def test_tasa_de_postulaciones():
    po = pd.DataFrame({"adjudicado": [True, False, False, True]})
    assert X.tasa(po) == {"postulaciones": 4, "adjudicadas": 2, "tasa": 50.0}
    assert X.tasa(po.iloc[0:0]) is None


def test_las_frases_no_juzgan(hecho):
    prohibidas = ("mejor", "peor", "rezag", "demasiad", "insuficiente", "excelente", "fracas")
    for f in (X.Filtros(), X.Filtros(macrozona="NORTE"), X.Filtros(region="MAGALLANES", desde=2000)):
        sel = X.filtrar(hecho, f)
        frases = [
            X.titulo_territorio(X.por_region(X.filtrar(hecho, f, territorio=False)), f),
            X.titulo_instituciones(X.por_institucion(sel), X.cifras(sel).proyectos),
            X.titulo_evolucion(X.por_anio(X.filtrar(hecho, f, anios=False), 1982, 2025), f),
        ]
        for frase in frases:
            assert not any(p in frase.lower() for p in prohibidas), frase


def test_montos_con_unidad():
    assert X.mil_millones(2.85e12) == "$2,85 billones"
    assert X.mil_millones(86_088_000_000) == "$86,1 mil millones"  # bajo 100: un decimal
    assert X.mil_millones(181_966_000_000) == "$182 mil millones"
    assert X.mil_millones(None) == "—"
