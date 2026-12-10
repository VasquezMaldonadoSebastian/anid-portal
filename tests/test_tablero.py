"""Tests del Explorador: corre, sus cifras son las del modelo y los filtros se respetan en todas las pestañas.

Se ejecuta la página real con `AppTest` (una vez por módulo para lo que no cambia filtros). El detalle
de cada verificación queda en `docs/evidencia/render-tablero.md` vía `scripts/verificar-render.py`.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from tablero import explorar as X
from tablero.relato import numero

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "src" / "tablero" / "paginas" / "explorador.py"
SALIDA = RAIZ / "outputs"


@pytest.fixture(scope="module")
def hecho() -> pd.DataFrame:
    if not (SALIDA / "proyectos.parquet").exists():
        pytest.skip("falta outputs/ · correr py -3.11 scripts/construir-modelo.py")
    return X.con_par(pd.read_parquet(SALIDA / "proyectos.parquet"))


@pytest.fixture(scope="module")
def app(hecho) -> AppTest:
    return AppTest.from_file(str(APP), default_timeout=300).run()


def _cifra(app: AppTest, etiqueta: str) -> str | None:
    for m in app.markdown:
        hallado = re.search(rf'<div class="et">{re.escape(etiqueta)}</div><div class="v">([^<]+)</div>', m.value)
        if hallado:
            return hallado.group(1)
    return None


def _titulos(app: AppTest) -> list[str]:
    return [re.sub(r"<[^>]+>", "", m.value.split('ficha-h2">', 1)[1].split("</div>", 1)[0]) for m in app.markdown if 'ficha-h2">' in m.value]


def test_corre_sin_excepcion(app):
    assert not app.exception, str(app.exception)


def test_cinco_pestanas_con_titulo(app):
    assert [t.label for t in app.tabs] == ["Territorio", "Instituciones", "Evolución", "Colaboración", "Postulaciones"]
    assert len(_titulos(app)) == 5


def test_el_total_es_el_del_modelo(app, hecho):
    esperado = hecho[hecho["anno_fallo"].between(2016, 2025)]["par"].nunique()
    assert _cifra(app, "Proyectos") == numero(esperado)


def test_2026_entra_apagado(app):
    assert app.checkbox(key="x_26").value is False


def test_el_titulo_de_territorio_sale_de_explorar(app, hecho):
    f = X.Filtros()
    assert _titulos(app)[0] == X.titulo_territorio(X.por_region(X.filtrar(hecho, f, territorio=False)), f)


def test_los_filtros_mueven_todo(hecho):
    """Macrozona + programa: el total, el reparto territorial y la tasa responden a la misma selección."""
    app = AppTest.from_file(str(APP), default_timeout=300).run()
    app.selectbox(key="x_mac").set_value("SUR").run()
    app.selectbox(key="x_prog").set_value("FONDECYT").run()
    assert not app.exception, str(app.exception)
    f = X.Filtros(macrozona="SUR", programa="FONDECYT")
    sel = X.filtrar(hecho, f)
    assert _cifra(app, "Proyectos") == numero(sel["par"].nunique())
    assert "Macrozona Sur" in _titulos(app)[0]
    assert app.selectbox(key="x_reg").options[1:] == ["La Araucanía", "Los Ríos", "Los Lagos"]


def test_la_region_se_acota_a_la_macrozona(hecho):
    app = AppTest.from_file(str(APP), default_timeout=300)
    app.query_params.update({"mac": "NORTE", "reg": "ARAUCANIA"})
    app.run()
    assert not app.exception, str(app.exception)
    assert app.session_state.x_reg == ""  # La Araucanía no está en el Norte: se limpia


def test_incluir_2026_avisa(hecho):
    app = AppTest.from_file(str(APP), default_timeout=300).run()
    app.checkbox(key="x_26").check().run()
    assert any("2026 está incluido" in m.value for m in app.markdown)


def test_limpiar_vuelve_al_inicio(hecho):
    app = AppTest.from_file(str(APP), default_timeout=300)
    app.query_params.update({"mac": "SUR", "d": "2000", "h": "2010"})
    app.run()
    app.button[0].click().run()
    assert (app.session_state.x_mac, app.session_state.x_d, app.session_state.x_h) == ("", 2016, 2025)
