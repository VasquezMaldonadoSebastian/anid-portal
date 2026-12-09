"""Portada del tablero: la ficha de cualquier territorio o institución.

Se elige qué mirar (país, macrozona, región o institución), con qué compararlo y el período; las
cifras, el resumen y los títulos de cada capítulo se escriben solos desde `outputs/fichas.json`
(ver `tablero/relato.py`). La selección vive en la URL (`?e=…&ref=…&d=…&h=…`) para compartirla.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[3]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from tablero import estilo, graficos  # noqa: E402
from tablero import relato as R  # noqa: E402

FICHAS = RAIZ / "outputs" / "fichas.json"
PERIODOS = {"Última década": (2016, 2025), "Últimos 5 años": (2021, 2025), "Desde 2000": (2000, 2025), "Todo": (1982, 2025)}
EJEMPLOS = ["r:ANTOFAGASTA", "m:SUR", "r:BIOBIO", "UNIVERSIDAD DE CONCEPCION", "UNIVERSIDAD DE LA FRONTERA", "pais"]
TIPO = {"pais": "país", "macrozona": "macrozona", "region": "región", "institucion": "institución"}


@st.cache_data(show_spinner="Cargando las fichas…")
def cargar() -> dict:
    return json.loads(FICHAS.read_text(encoding="utf-8"))


def _ejemplos(F: R.Fichas) -> list[str]:
    salida = []
    for e in EJEMPLOS:
        if e in F:
            salida.append(e)
        else:  # nombre de institución → su id
            salida += [i for i in F.ids("institucion") if F.datos["instituciones"].get(i[2:]) == e][:1]
    return salida


def _estado_inicial(F: R.Fichas) -> None:
    """Primera carga: la selección sale de la URL; si no trae nada, el país en la última década."""
    if "f_e" in st.session_state:
        return
    q = st.query_params
    e = q.get("e", "pais")
    st.session_state.f_e = e if e in F else "pais"
    ref = q.get("ref")
    st.session_state.f_ref = ref if ref in F else ("" if ref == "" or st.session_state.f_e == "pais" else "pais")
    try:
        d, h = int(q.get("d", 2016)), int(q.get("h", 2025))
    except ValueError:
        d, h = 2016, 2025
    d, h = sorted((max(F.anio_min, min(F.anio_max, d)), max(F.anio_min, min(F.anio_max, h))))
    st.session_state.f_d, st.session_state.f_h = d, h


def _al_cambiar_entidad() -> None:
    """Chile se mira sin comparación; cualquier otra entidad, contra el país salvo que ya tenga otra."""
    e, ref = st.session_state.f_e, st.session_state.f_ref
    if e == "pais":
        st.session_state.f_ref = "" if ref == "pais" else ref
    elif ref in ("", e):
        st.session_state.f_ref = "pais"


def _al_elegir_periodo() -> None:
    elegido = st.session_state.get("f_periodo")
    if elegido in PERIODOS:
        st.session_state.f_d, st.session_state.f_h = PERIODOS[elegido]


def _ir_a(ident: str) -> None:
    st.session_state.f_e = ident
    st.session_state.f_ref = "" if ident == "pais" else "pais"


def _ordenar_desde_hasta() -> None:
    if st.session_state.f_d > st.session_state.f_h:
        st.session_state.f_d, st.session_state.f_h = st.session_state.f_h, st.session_state.f_d


def capitulo(numero: str, titulo: str) -> None:
    st.markdown(f'<div class="ficha-num">{numero}</div><div class="ficha-h2">{titulo}</div>', unsafe_allow_html=True)


def main() -> None:
    if not FICHAS.exists():
        st.error(f"Falta {FICHAS}. Correr: py -3.11 scripts/exportar-fichas.py")
        st.stop()
    F = R.Fichas(cargar())
    _estado_inicial(F)
    if "_ir_a" in st.session_state:  # clic en una barra: se aplica antes de dibujar los controles
        _ir_a(st.session_state.pop("_ir_a"))

    opciones = ["pais", *F.ids("macrozona"), *F.ids("region"), *F.ids("institucion")]
    etiqueta = lambda i: f"{F.nombre(i)} · {TIPO[F[i]['tipo']]}" if i != "pais" else "Chile · todo el país"  # noqa: E731

    cabecera = st.container()
    c1, c2, c3, c4 = st.columns([2.2, 1.8, 0.9, 0.9])
    c1.selectbox("Territorio o institución", opciones, format_func=etiqueta, key="f_e", on_change=_al_cambiar_entidad)
    c2.selectbox("Comparar con", ["", *opciones], format_func=lambda i: "Sin comparación" if not i else etiqueta(i), key="f_ref")
    anios = list(range(F.anio_min, F.anio_max + 1))
    c3.selectbox("Desde", anios, key="f_d", on_change=_ordenar_desde_hasta)
    c4.selectbox("Hasta", anios, key="f_h", on_change=_ordenar_desde_hasta)
    st.session_state.f_periodo = next((k for k, v in PERIODOS.items() if v == (st.session_state.f_d, st.session_state.f_h)), None)
    st.pills("Período", list(PERIODOS), key="f_periodo", on_change=_al_elegir_periodo)
    ejemplo = st.pills("Prueba con", _ejemplos(F), format_func=F.nombre, key="f_ejemplo", default=None)
    if ejemplo and ejemplo != st.session_state.f_e:
        st.session_state["_ir_a"] = ejemplo
        del st.session_state["f_ejemplo"]
        st.rerun()

    e, ref, a, b = st.session_state.f_e, st.session_state.f_ref or None, st.session_state.f_d, st.session_state.f_h
    st.query_params.update({"e": e, "ref": ref or "", "d": str(a), "h": str(b)})
    nom, base = F.nombre(e), F.datos["deflactores"].get("base", 2010)
    tipo = F[e]["tipo"]

    # -------- cabecera y cifras
    corte = (F.datos.get("corte") or {}).get("fecha", "")
    cabecera.markdown(
        f'<div class="ficha-kicker">Ficha ANID · {R.periodo(a, b)} · corte {corte}</div>'
        f'<div class="ficha-titulo">{nom}</div><div class="ficha-tipo">{F.descripcion(e)}</div>',
        unsafe_allow_html=True,
    )
    c = R.cifras(F, e, a, b)
    vs = f"vs {c.previo[0]}–{c.previo[1]}" if c.previo else "sin período anterior en la serie"
    if c.monto is None:
        monto, unidad = "—", f"pesos de {base}"
    elif c.monto >= 1e6:
        monto, unidad = f"${R.numero(c.monto / 1e6, 2)}", f"billones de pesos de {base}"
    else:
        monto, unidad = f"${R.numero(c.monto / 1e3, 0 if c.monto >= 1e4 else 1)}", f"miles de millones de pesos de {base}"
    tarjetas = [
        estilo.cifra_ficha("Proyectos", R.numero(c.proyectos), f"{estilo.variacion(c.var_proyectos, '%')} {vs}"),
        estilo.cifra_ficha("Monto real", monto, unidad + (f"<br>{estilo.variacion(c.var_monto, '%')} {vs}" if c.previo else "")),
        estilo.cifra_ficha("Promedio anual", R.numero(c.proyectos / (b - a + 1)), "proyectos por año")
        if e == "pais"
        else estilo.cifra_ficha("Del total nacional", f"{R.numero(c.participacion, 1)}%", f"{estilo.variacion(c.var_participacion, 'pts')} {vs}"),
        estilo.cifra_ficha(
            "Liderados por mujeres",
            "—" if c.mujeres is None else f"{R.numero(c.mujeres)}%",
            f"{estilo.variacion(c.var_mujeres, 'pts')} {vs}" if c.previo else "de los proyectos con sexo informado",
        ),
    ]
    st.markdown(f'<div class="ficha-cifras">{"".join(tarjetas)}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="ficha-resumen">{estilo.negritas(R.resumen(F, e, a, b))}</div>', unsafe_allow_html=True)

    nom_ref = F.nombre(ref) if ref else None

    # -------- 01 evolución
    capitulo("01 · Evolución", R.titulo_evolucion(F, e, a, b))
    metricas = {
        "Proyectos": ("proyectos", "Proyectos por año", lambda v: f"{R.numero(v)} proyectos"),
        "Monto real": ("monto", f"Miles de millones de pesos de {base}", lambda v: f"${R.numero(v, 1)} mil millones"),
    }
    if e != "pais":
        metricas["% del país"] = ("participacion", "% de los proyectos del país", lambda v: f"{R.numero(v, 2)}%")
    eleccion = st.segmented_control("Métrica", list(metricas), default="Proyectos", key="f_metrica", label_visibility="collapsed") or "Proyectos"
    clave, titulo_y, formato = metricas.get(eleccion, metricas["Proyectos"])
    filas = [{"anio": x, "valor": v, "serie": nom} for x, v in R.serie_anual(F, e, clave)]
    if clave == "participacion" and ref and ref != "pais":
        filas += [{"anio": x, "valor": v, "serie": nom_ref} for x, v in R.serie_anual(F, ref, clave)]
    st.altair_chart(graficos.lineas(pd.DataFrame(filas).dropna(), (a, b), titulo_y, formato), width="stretch", theme=None)
    st.caption("Toda la serie 1982–2025; la franja marca el período elegido.")

    # -------- 02 áreas
    capitulo("02 · Qué se investiga", R.titulo_areas(F, e, ref, a, b))
    areas = pd.DataFrame(R.filas_areas(F, e, ref, a, b))
    if sum(F.vector(e, "a", a, b)):
        st.altair_chart(graficos.pares(areas, nom, nom_ref), width="stretch", theme=None)
        st.caption(f"{R.periodo(a, b)}, % de los proyectos con área OCDE informada de cada uno.")

    # -------- 03 programas
    capitulo("03 · Con qué instrumentos", R.titulo_programas(F, e, ref, a, b))
    progs = pd.DataFrame(R.filas_programas(F, e, ref, a, b)).rename(columns={"programa": "nombre"})
    if len(progs):
        if not ref:
            progs = progs.drop(columns="referencia")
        st.altair_chart(graficos.barras(progs, "Programa", nom_ref), width="stretch", theme=None)
        st.caption(
            f"{R.periodo(a, b)}. Los 10 programas con más proyectos del país; el resto en «Otros programas»."
            + (f" La marca naranja es {F.articulo(ref)}." if ref else "")
        )

    # -------- 04 quién / dónde
    es_inst = tipo == "institucion"
    capitulo("04 · Dónde ejecuta" if es_inst else "04 · Quién ejecuta", R.titulo_quien(F, e, a, b))
    quien = pd.DataFrame(R.filas_quien(F, e, a, b))
    if len(quien):
        evento = st.altair_chart(
            graficos.barras(quien, "Región" if es_inst else "Institución", seleccion="abrir"),
            width="stretch", theme=None, on_select="rerun", key=f"quien_{e}_{a}_{b}",
        )
        elegido = [s.get("id") for s in (evento.selection.get("abrir") or [])] if evento else []
        if elegido and elegido[0] and elegido[0] != e:
            st.session_state["_ir_a"] = elegido[0]
            st.rerun()
        st.caption(
            f"{R.periodo(a, b)}. "
            + ("Un proyecto multirregional cuenta en cada región." if es_inst else "Entre las 15 instituciones con más proyectos desde 1982; un proyecto puede tener más de una.")
            + " Haz clic en una barra para abrir su ficha."
        )

    # -------- 05 mujeres
    capitulo("05 · Quién lidera", R.titulo_mujeres(F, e, ref, a, b))
    filas = [{"anio": x, "valor": v, "serie": nom} for x, v in R.serie_anual(F, e, "mujeres")]
    if ref:
        filas += [{"anio": x, "valor": v, "serie": nom_ref} for x, v in R.serie_anual(F, ref, "mujeres")]
    st.altair_chart(
        graficos.lineas(pd.DataFrame(filas).dropna(), (a, b), "% con una mujer como responsable", lambda v: f"{R.numero(v, 1)}%"),
        width="stretch", theme=None,
    )
    st.caption("Sobre los proyectos con sexo informado; se omiten los años con menos de 10.")

    # -------- 06 tasa
    capitulo("06 · Postulación y adjudicación", R.titulo_tasa(F, e, ref, a, b))
    if es_inst:
        st.caption("ANID no publica la institución de las postulaciones no adjudicadas: no hay tasa por institución.")
    else:
        filas = [{"anio": x, "valor": v, "serie": nom} for x, v in R.serie_anual(F, e, "tasa")]
        if ref and F[ref].get("t"):
            filas += [{"anio": x, "valor": v, "serie": nom_ref} for x, v in R.serie_anual(F, ref, "tasa")]
        datos = pd.DataFrame(filas).dropna()
        datos = datos[datos["anio"] >= 2016]
        if len(datos):
            st.altair_chart(
                graficos.lineas(datos, (max(a, 2016), b), "% de postulaciones adjudicadas", lambda v: f"{R.numero(v, 1)}%", dominio=(2016, 2025), alto=220),
                width="stretch", theme=None,
            )
        st.caption("Sólo concursos de proyectos (no becas); ANID publica postulaciones desde 2016.")

    with st.expander("Cómo leer estas cifras"):
        st.markdown(
            f"""
- **Proyecto** = un código adjudicado en un año. Un código puede repetirse (renovaciones); se cuenta una vez por año.
- **Monto real** = pesos de {base}, deflactados con el IPC anual de Chile ({F.datos['deflactores'].get('fuente', '')}). Permite comparar años.
- **Región y macrozona** = de ejecución, según ANID. Un proyecto que se ejecuta en dos regiones cuenta en ambas; por eso las regiones suman algo más que el país.
- **Macrozonas** según la clasificación de ANID: Coquimbo en Centro, O'Higgins en Centro Sur y la Región Metropolitana como macrozona propia.
- **Instituciones**: las que suman al menos 15 proyectos desde 1982.
- **2026 queda fuera**: el año no tiene IPC cerrado.
- **Período anterior** = el tramo de igual duración inmediatamente antes del elegido.
- Más detalle y todos los filtros en la página **Explorador**.
"""
        )
    st.caption(
        f"Datos: ANID-GITHUB (CC0), corte {corte} · manifiesto {(F.datos.get('corte') or {}).get('sha256_manifiesto', '')[:12]}… · "
        f"la URL guarda esta selección para compartirla."
    )


main()
