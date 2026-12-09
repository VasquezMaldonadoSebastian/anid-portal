"""La portada (Ficha) corre, responde a la selección y no se rompe con ninguna entidad."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tablero import relato as R

RAIZ = Path(__file__).resolve().parents[1]
FICHA = RAIZ / "src" / "tablero" / "paginas" / "ficha.py"
ENRUTADOR = RAIZ / "src" / "tablero" / "app.py"
FICHAS = RAIZ / "outputs" / "fichas.json"


@pytest.fixture(scope="module")
def F() -> R.Fichas:
    if not FICHAS.exists():
        pytest.skip("falta outputs/fichas.json")
    return R.Fichas(json.loads(FICHAS.read_text(encoding="utf-8")))


def _titulos(app: AppTest) -> list[str]:
    return [m.value.split('ficha-h2">', 1)[1].removesuffix("</div>") for m in app.markdown if 'ficha-h2">' in m.value]


def test_el_enrutador_abre_la_ficha(F):
    app = AppTest.from_file(str(ENRUTADOR), default_timeout=300).run()
    assert not app.exception, str(app.exception)
    assert any("ficha-titulo" in m.value for m in app.markdown)


def test_abre_en_chile_con_seis_capitulos(F):
    app = AppTest.from_file(str(FICHA), default_timeout=120).run()
    assert not app.exception, str(app.exception)
    assert any(">Chile<" in m.value for m in app.markdown)
    assert len(_titulos(app)) == 6
    assert app.session_state.f_ref == ""


def test_la_url_abre_la_seleccion(F):
    app = AppTest.from_file(str(FICHA), default_timeout=120)
    app.query_params.update({"e": "r:BIOBIO", "ref": "m:CENTRO SUR", "d": "2010", "h": "2019"})
    app.run()
    assert not app.exception, str(app.exception)
    assert (app.session_state.f_e, app.session_state.f_ref, app.session_state.f_d, app.session_state.f_h) == (
        "r:BIOBIO", "m:CENTRO SUR", 2010, 2019,
    )
    assert R.titulo_evolucion(F, "r:BIOBIO", 2010, 2019) in _titulos(app)


def test_una_url_invalida_no_rompe(F):
    app = AppTest.from_file(str(FICHA), default_timeout=120)
    app.query_params.update({"e": "r:NO EXISTE", "d": "abc"})
    app.run()
    assert not app.exception, str(app.exception)
    assert app.session_state.f_e == "pais"


@pytest.mark.parametrize("tipo", ["macrozona", "region", "institucion"])
def test_cualquier_entidad_y_periodo_corto(F, tipo):
    """Todas las entidades de un tipo, en un período de un año (el caso con más vacíos)."""
    app = AppTest.from_file(str(FICHA), default_timeout=300).run()
    for ident in F.ids(tipo):
        app.selectbox(key="f_e").set_value(ident)
        app.selectbox(key="f_d").set_value(2025)
        app.run()
        assert not app.exception, f"{ident}: {app.exception}"
        assert len(_titulos(app)) == 6, ident
