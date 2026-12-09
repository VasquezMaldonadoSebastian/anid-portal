"""ANID-Portal — tablero de la cartera de proyectos adjudicados por ANID.

Levantar:  py -3.11 -m streamlit run src/tablero/app.py

Dos páginas:
- **Ficha** (portada): cualquier territorio o institución, con referencia y período a elección; los
  textos se escriben desde las cifras (`paginas/ficha.py`, `relato.py`).
- **Explorador**: los cinco cortes de siempre con todos los filtros (`paginas/explorador.py`).

Ninguna página lee los CSV crudos: consumen el modelo curado de `outputs/`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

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
