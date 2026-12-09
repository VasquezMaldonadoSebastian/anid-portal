"""ANID-Portal — tablero de la cartera de proyectos adjudicados por ANID.

Levantar:  py -3.11 -m streamlit run src/tablero/app.py

Dos páginas:
- **Ficha** (portada): cualquier territorio o institución, con referencia y período a elección; los
  textos se escriben desde las cifras (`paginas/ficha.py`, `relato.py`).
- **Explorador**: los cinco cortes de siempre con todos los filtros (`paginas/explorador.py`).

Ninguna página lee los CSV crudos: consumen el modelo curado de `outputs/`.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parents[2]
SRC = RAIZ / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# Módulos que otros importan por nombre: se recargan primero para que los demás vean la versión nueva.
_PRIMERO = ("tablero.estilo", "tablero.relato", "tablero.datos")


def codigo_al_dia() -> None:
    """Recarga los módulos del proyecto si el código cambió desde la última ejecución.

    Streamlit Community Cloud trae cada commit nuevo **sin reiniciar Python**: los módulos ya
    importados (`tablero.estilo`, `modelo.…`) quedan en memoria con su versión anterior, y un
    `from tablero.estilo import NOMBRE_NUEVO` falla con ImportError (pasó al publicar la Ficha).
    La huella es la fecha de modificación de cada `.py` de `src/`; si cambió, se recargan en orden
    de dependencias. En un proceso nuevo la primera recarga es inmediata y no cambia nada.
    """
    huella = tuple((str(a), a.stat().st_mtime_ns) for a in sorted(SRC.rglob("*.py")))
    if getattr(sys, "_anid_portal_huella", None) == huella:
        return
    propios = [
        n for n, m in list(sys.modules.items())
        if n.split(".")[0] in ("homologacion", "modelo", "tablero")
        and getattr(m, "__file__", None) and Path(m.__file__).resolve().is_relative_to(SRC)
    ]
    for nombre in sorted(propios, key=lambda n: (n not in _PRIMERO, _PRIMERO.index(n) if n in _PRIMERO else 0, n)):
        importlib.reload(sys.modules[nombre])
    sys._anid_portal_huella = huella


codigo_al_dia()

from tablero import estilo  # noqa: E402

AQUI = Path(__file__).resolve().parent

st.set_page_config(page_title="ANID-Portal · proyectos adjudicados por ANID", page_icon="📊", layout="wide")
estilo.aplicar()
pagina = st.navigation(
    [
        st.Page(AQUI / "paginas" / "ficha.py", title="Ficha", icon="🔎", default=True, url_path="ficha"),
        st.Page(AQUI / "paginas" / "explorador.py", title="Explorador", icon="📊", url_path="explorador"),
    ],
    position="top",
)
pagina.run()
