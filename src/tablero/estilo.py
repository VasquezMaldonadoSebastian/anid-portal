"""Identidad visual del tablero: un solo lugar para colores, formatos y avisos.

Regla del proyecto: **ninguna vista define colores ni formatos a mano**. Todo sale de acá, para
que el tablero se vea igual en las cinco vistas y para poder cambiarlo en un sitio.
"""

from __future__ import annotations

import re

import streamlit as st

# ---------------------------------------------------------------- tokens

COLOR = {
    "tinta": "#0F172A",  # texto principal
    "tinta_suave": "#475569",  # texto secundario
    "borde": "#E2E8F0",
    "fondo": "#F8FAFC",
    "superficie": "#FFFFFF",
    "primario": "#00539B",  # azul institucional
    "acento": "#00A0DF",
    "alerta": "#B45309",  # avisos de alcance (unidad, moneda, corte)
    "aviso_fondo": "#FFFBEB",  # fondo de los avisos: token, no literal en el CSS
    "ok": "#047857",
    "baja": "#B42318",  # variación negativa en la ficha (siempre con ▼ y signo, nunca sólo color)
    "serie": ["#00539B", "#00A0DF", "#7C3AED", "#B45309", "#047857", "#64748B"],
    # ficha: la entidad elegida contra su referencia (par validado para daltonismo y contraste)
    "foco": "#00539B",
    "referencia": "#C2410C",
    "contexto": "#B6BEC9",  # barras que no son la principal
}
OPACIDAD_FRANJA = 0.07  # el período elegido se marca con el color de foco, casi transparente

TIPOGRAFIA = {
    "familia": '"Segoe UI", "Inter", system-ui, -apple-system, sans-serif',
    "titulo": "1.6rem",
    "subtitulo": "1.05rem",
    "cuerpo": "0.95rem",
    "menudo": "0.8rem",
}

UNIDADES = {
    "filas": "filas",
    "codigos": "códigos",
    "proyectos": "proyectos",
}

MEDIDAS = {
    "filas": "filas",
    "codigos": "códigos de proyecto",
    "proyectos": "proyectos (par código · año)",
}

_COLOR_SERIE = "color"
_CSS = f"""
<style>
  .stApp {{ background: {COLOR["fondo"]}; font-family: {TIPOGRAFIA["familia"]}; }}
  h1, h2, h3, h4 {{ color: {COLOR["tinta"]}; font-family: {TIPOGRAFIA["familia"]}; }}
  h1 {{ font-size: {TIPOGRAFIA["titulo"]}; }}
  h3 {{ font-size: {TIPOGRAFIA["subtitulo"]}; }}
  .anid-tarjeta {{
      background: {COLOR["superficie"]}; border: 1px solid {COLOR["borde"]};
      border-radius: 10px; padding: 0.9rem 1rem; height: 100%;
  }}
  .anid-tarjeta .etiqueta {{
      color: {COLOR["tinta_suave"]}; font-size: {TIPOGRAFIA["menudo"]};
      text-transform: uppercase; letter-spacing: 0.04em;
  }}
  .anid-tarjeta .valor {{
      color: {COLOR["tinta"]}; font-size: 1.5rem; font-weight: 600; line-height: 1.2;
  }}
  .anid-tarjeta .unidad {{ color: {COLOR["tinta_suave"]}; font-size: {TIPOGRAFIA["menudo"]}; }}
  .anid-aviso {{
      background: {COLOR["aviso_fondo"]}; border-left: 4px solid {COLOR["alerta"]};
      padding: 0.6rem 0.9rem; border-radius: 6px; color: {COLOR["tinta"]};
      font-size: {TIPOGRAFIA["cuerpo"]};
  }}
  .anid-pie {{ color: {COLOR["tinta_suave"]}; font-size: {TIPOGRAFIA["menudo"]}; }}
  /* ficha */
  .ficha-kicker {{ color: {COLOR["tinta_suave"]}; font-size: 0.78rem; font-weight: 600;
      letter-spacing: 0.08em; text-transform: uppercase; }}
  .ficha-titulo {{ color: {COLOR["tinta"]}; font-size: clamp(2rem, 4.6vw, 3rem); font-weight: 750;
      letter-spacing: -0.02em; line-height: 1.05; margin: 0.35rem 0 0.2rem; }}
  .ficha-tipo {{ color: {COLOR["tinta_suave"]}; font-size: 1rem; margin-bottom: 0.4rem; }}
  .ficha-cifras {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: {COLOR["borde"]};
      border: 1px solid {COLOR["borde"]}; border-radius: 14px; overflow: hidden; margin: 0.6rem 0 0.4rem; }}
  .ficha-cifra {{ background: {COLOR["superficie"]}; padding: 0.9rem 1.1rem; }}
  .ficha-cifra .et {{ color: {COLOR["tinta_suave"]}; font-size: 0.75rem; font-weight: 600;
      letter-spacing: 0.05em; text-transform: uppercase; }}
  .ficha-cifra .v {{ color: {COLOR["tinta"]}; font-size: 1.9rem; font-weight: 700; letter-spacing: -0.02em;
      line-height: 1.15; margin: 0.2rem 0 0.3rem; }}
  .ficha-cifra .d {{ color: {COLOR["tinta_suave"]}; font-size: 0.82rem; }}
  .ficha-cifra .sube {{ color: {COLOR["ok"]}; font-weight: 600; }}
  .ficha-cifra .baja {{ color: {COLOR["baja"]}; font-weight: 600; }}
  .ficha-cifra .igual {{ color: {COLOR["tinta_suave"]}; font-weight: 600; }}
  .ficha-resumen {{ color: {COLOR["tinta_suave"]}; font-size: 1.12rem; line-height: 1.6; max-width: 66ch; }}
  .ficha-resumen b {{ color: {COLOR["tinta"]}; }}
  .ficha-num {{ color: {COLOR["foco"]}; font-weight: 700; font-size: 0.85rem; margin-top: 1.6rem;
      padding-top: 1.4rem; border-top: 1px solid {COLOR["borde"]}; }}
  .ficha-h2 {{ color: {COLOR["tinta"]}; font-size: clamp(1.3rem, 2.6vw, 1.7rem); font-weight: 700;
      line-height: 1.25; letter-spacing: -0.01em; margin: 0.3rem 0 0.6rem; max-width: 34ch; }}
  @media (max-width: 720px) {{ .ficha-cifras {{ grid-template-columns: 1fr 1fr; }} }}
</style>
"""


def aplicar() -> None:
    """Inyecta los tokens en la página. Se llama una vez, al principio de `app.py`."""
    st.markdown(_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- formato chileno


def numero(valor: float | int | None, decimales: int = 0) -> str:
    """Formatea con separador de miles chileno. Los nulos se muestran como «—», no como 0."""
    if valor is None or (isinstance(valor, float) and valor != valor):
        return "—"
    formateado = f"{valor:,.{decimales}f}"
    return formateado.replace(",", "\u00a0").replace(".", ",").replace("\u00a0", ".")


def pesos(valor: float | None, real: bool = False) -> str | None:
    """Monto grande en una unidad legible, sin esconder cuál es."""
    if valor is None or valor != valor:
        return "—"
    etiqueta = "pesos del año base" if real else "pesos"
    if abs(valor) >= 1_000_000_000:
        return f"${numero(valor / 1_000_000_000, 1)} mil millones ({etiqueta})"
    if abs(valor) >= 1_000_000:
        return f"${numero(valor / 1_000_000, 1)} millones ({etiqueta})"
    return f"${numero(valor, 0)} ({etiqueta})"


def tarjeta(etiqueta: str, valor: str, unidad: str = "") -> str:
    """Tarjeta con la unidad SIEMPRE visible: es la regla R8/H8 del proyecto."""
    sufijo = f'<div class="unidad">{unidad}</div>' if unidad else ""
    return (
        f'<div class="anid-tarjeta"><div class="etiqueta">{etiqueta}</div>'
        f'<div class="valor">{valor}</div>{sufijo}</div>'
    )


def negritas(texto: str) -> str:
    """`**x**` → `<b>x</b>`. Dentro de un bloque HTML, Streamlit no interpreta Markdown: sin esto
    los avisos mostraban los asteriscos literales."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)


def aviso(texto: str) -> str:
    return f'<div class="anid-aviso">{negritas(texto)}</div>'


def variacion(valor: float | None, unidad: str) -> str:
    """Variación con flecha, signo y color: «▲ +12,6%» · «▼ -0,1 pts». El color nunca va solo."""
    if valor is None or valor != valor:
        return ""
    umbral = 0.3 if unidad == "pts" else 2
    clase = "igual" if abs(valor) < umbral else ("sube" if valor > 0 else "baja")
    flecha = "●" if clase == "igual" else ("▲" if valor > 0 else "▼")
    signo = "+" if valor > 0 else ""
    sufijo = " pts" if unidad == "pts" else "%"
    return f'<span class="{clase}">{flecha} {signo}{numero(valor, 1)}{sufijo}</span>'


def cifra_ficha(etiqueta: str, valor: str, detalle: str) -> str:
    return f'<div class="ficha-cifra"><div class="et">{etiqueta}</div><div class="v">{valor}</div><div class="d">{detalle}</div></div>'
