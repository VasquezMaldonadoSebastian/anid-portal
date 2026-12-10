"""Explorador: todos los proyectos adjudicados, con filtros que se combinan (página «Explorador»).

Mismo lenguaje que la Ficha: filtros arriba, cuatro cifras, un título que afirma algo en cada pestaña
(escrito por `tablero/explorar.py` desde las cifras), gráficos Altair y tablas con descarga. Una
sola unidad visible, proyectos (par código · año), medida directo sobre la selección. Los filtros
viven en la URL (`?mac=…&reg=…&sub=…&prog=…&d=…&h=…&y26=1`).
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[3]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from tablero import datos, estilo, graficos  # noqa: E402
from tablero import explorar as X  # noqa: E402
from tablero.relato import MACROZONA, numero, titular  # noqa: E402

ANIO_MIN, ANIO_MAX = 1982, 2025
CLAVES = {"x_mac": "mac", "x_reg": "reg", "x_sub": "sub", "x_prog": "prog"}


# ---------------------------------------------------------------- datos (en caché)


@st.cache_data(show_spinner="Preparando el hecho…")
def hecho() -> pd.DataFrame:
    return X.con_par(datos.cargar("proyectos"))


@st.cache_data(show_spinner="Calculando la red de colaboración…")
def colaboracion() -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    co = datos.cargar("colaboracion")
    nombres = co.groupby("institucion_clave")["institucion"].agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "")
    return X.pares_por_anio(co), nombres.to_dict(), co[["codigo_proyecto", "anno_fallo"]].drop_duplicates()


@st.cache_data
def postulaciones() -> pd.DataFrame:
    return X.postulaciones_de_proyectos(datos.cargar("postulaciones"))


# ---------------------------------------------------------------- estado de los filtros


def _estado_inicial() -> None:
    if "x_d" in st.session_state:
        return
    q = st.query_params
    for clave, param in CLAVES.items():
        st.session_state[clave] = q.get(param, "")
    try:
        d, h = int(q.get("d", 2016)), int(q.get("h", 2025))
    except ValueError:
        d, h = 2016, 2025
    d, h = sorted((min(max(d, ANIO_MIN), ANIO_MAX), min(max(h, ANIO_MIN), ANIO_MAX)))
    st.session_state.x_d, st.session_state.x_h = d, h
    st.session_state.x_26 = q.get("y26") == "1"


def _limpiar() -> None:
    for clave in CLAVES:
        st.session_state[clave] = ""
    st.session_state.x_d, st.session_state.x_h, st.session_state.x_26 = 2016, 2025, False


def _ordenar_anios() -> None:
    if st.session_state.x_d > st.session_state.x_h:
        st.session_state.x_d, st.session_state.x_h = st.session_state.x_h, st.session_state.x_d


def _aplicar_clic() -> None:
    """Un clic en una barra (región o macrozona) se aplica antes de dibujar los filtros."""
    if "_x_reg" in st.session_state:
        region, macro = st.session_state.pop("_x_reg")
        st.session_state.x_reg = "" if region == st.session_state.get("x_reg") else region
        if st.session_state.x_reg and macro:
            st.session_state.x_mac = macro
    if "_x_mac" in st.session_state:
        macro = st.session_state.pop("_x_mac")
        st.session_state.x_mac = "" if macro == st.session_state.get("x_mac") else macro
        st.session_state.x_reg = ""


# ---------------------------------------------------------------- piezas


def titulo(texto: str, bajada: str = "") -> None:
    html = f'<div class="ficha-h2">{texto}</div>'
    if bajada:
        html += f'<div class="ficha-resumen" style="font-size:1rem;margin-bottom:.4rem">{estilo.negritas(bajada)}</div>'
    st.markdown(html, unsafe_allow_html=True)


def tabla(df: pd.DataFrame, nombre: str, columnas: dict, alto: int | None = None) -> None:
    """Tabla en formato chileno y su descarga en CSV (punto y coma, coma decimal).

    `columnas`: nombre → False si es texto, o la cantidad de decimales si es número. Los números se
    muestran con punto de miles en todos los casos («1.069», también con cuatro cifras), pero la
    columna sigue siendo numérica: ordenar por ella ordena por el valor, no por el texto.
    """
    vista = df[list(columnas)]
    formatos = {c: (lambda v, d=dec: numero(v, d)) for c, dec in columnas.items() if dec is not False}
    st.dataframe(vista.style.format(formatos, na_rep="—"), hide_index=True, width="stretch", height=alto or "auto")
    st.download_button(
        "Descargar CSV", df[list(columnas)].to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name=f"anid-{nombre}.csv", mime="text/csv", key=f"csv_{nombre}",
    )


def _montos_en(df: pd.DataFrame) -> pd.DataFrame:
    """Montos en millones redondeados para las tablas."""
    return df.assign(nominal=(df["nominal"] / 1e6).round(), real=(df["real"] / 1e6).round())


def _clic(evento, nombre: str):
    if not evento:
        return None
    seleccion = (evento.selection or {}).get(nombre) or []
    return seleccion[0].get("id") if seleccion else None


# ---------------------------------------------------------------- página


def main() -> None:
    estilo.aplicar()
    try:
        meta = datos.cargar_meta()
        h = hecho()
    except datos.ModeloAusente as error:
        st.error(str(error))
        st.stop()

    _estado_inicial()
    _aplicar_clic()
    corte = meta["corte"]["fecha"]
    st.markdown(
        f'<div class="ficha-kicker">Explorador · corte {corte}</div><div class="ficha-titulo">Explorador</div>'
        '<div class="ficha-tipo">Todos los proyectos adjudicados por ANID desde 1982, con filtros que se combinan. '
        "Para la historia de un territorio o una institución, la página <b>Ficha</b> la cuenta sola.</div>",
        unsafe_allow_html=True,
    )

    # -------- filtros
    macros = [m for m in X.ORDEN_MACROZONAS if (h["macrozona"] == m).any()]
    base_reg = h[h["macrozona"].eq(st.session_state.x_mac)] if st.session_state.x_mac else h
    presentes = set(base_reg["region"].dropna())
    regiones = [r for r in X.ORDEN_REGIONES if r in presentes] + sorted(presentes - set(X.ORDEN_REGIONES))
    if st.session_state.x_reg and st.session_state.x_reg not in regiones:
        st.session_state.x_reg = ""
    subdirecciones = sorted(h["subdireccion"].dropna().unique())
    programas = sorted(h["programa"].dropna().unique())
    if st.session_state.x_sub not in ["", *subdirecciones]:
        st.session_state.x_sub = ""
    if st.session_state.x_prog not in ["", *programas]:
        st.session_state.x_prog = ""

    c = st.columns([1.1, 1.2, 1.4, 1.4, 0.75, 0.75, 0.9], vertical_alignment="bottom")
    c[0].selectbox("Macrozona", ["", *macros], format_func=lambda m: MACROZONA.get(m, m) if m else "Todas", key="x_mac")
    c[1].selectbox("Región", ["", *regiones], format_func=lambda r: X.nombre_region(r) if r else "Todas", key="x_reg")
    c[2].selectbox("Subdirección", ["", *subdirecciones], format_func=lambda s: s.capitalize() if s else "Todas", key="x_sub")
    c[3].selectbox("Programa", ["", *programas], format_func=lambda p: (p if len(p) <= 28 else titular(p)) if p else "Todos", key="x_prog")
    anios = list(range(ANIO_MIN, ANIO_MAX + 1))
    c[4].selectbox("Desde", anios, key="x_d", on_change=_ordenar_anios)
    c[5].selectbox("Hasta", anios, key="x_h", on_change=_ordenar_anios)
    c[6].checkbox("Incluir 2026", key="x_26", help="La base declara el corte en 2025 y 2026 no tiene IPC cerrado: entra al monto nominal, no al real.")

    f = X.Filtros(
        macrozona=st.session_state.x_mac, region=st.session_state.x_reg, subdireccion=st.session_state.x_sub,
        programa=st.session_state.x_prog, desde=st.session_state.x_d, hasta=st.session_state.x_h,
        incluir_2026=st.session_state.x_26,
    )
    st.query_params.from_dict({
        **{p: st.session_state[k] for k, p in CLAVES.items() if st.session_state[k]},
        "d": str(f.desde), "h": str(f.hasta), **({"y26": "1"} if f.incluir_2026 else {}),
    })
    partes = [
        f.macrozona and f"Macrozona {MACROZONA.get(f.macrozona, f.macrozona)}", f.region and X.nombre_region(f.region),
        f.subdireccion and f.subdireccion.capitalize(), f.programa, f.periodo(),
    ]
    filtrado = any([f.macrozona, f.region, f.subdireccion, f.programa, f.incluir_2026]) or (f.desde, f.hasta) != (2016, 2025)
    m1, m2 = st.columns([5, 1], vertical_alignment="center")
    m1.markdown(f'<div class="ficha-tipo">Mostrando: <b>{" · ".join(p for p in partes if p)}</b></div>', unsafe_allow_html=True)
    if filtrado:
        m2.button("Limpiar filtros", on_click=_limpiar, type="tertiary")

    # -------- cifras
    sel = X.filtrar(h, f)
    cif = X.cifras(sel, X.filtrar(h, replace(f, incluir_2026=True)))
    st.markdown(
        '<div class="ficha-cifras">'
        + estilo.cifra_ficha("Proyectos", numero(cif.proyectos), "adjudicados (par código · año)")
        + estilo.cifra_ficha("Monto nominal", X.mil_millones(cif.nominal), "pesos de cada año")
        + estilo.cifra_ficha("Monto real", X.mil_millones(cif.real), f"pesos de {meta['deflactores']['base']}")
        + estilo.cifra_ficha("Instituciones", numero(cif.instituciones), "con al menos un proyecto")
        + "</div>",
        unsafe_allow_html=True,
    )
    if f.incluir_2026:
        st.markdown(estilo.aviso("**2026 está incluido.** Sus montos entran al nominal y quedan fuera del real (el año no tiene IPC cerrado)."), unsafe_allow_html=True)
    elif cif.filas_2026:
        st.caption(f"{numero(cif.filas_2026)} filas con fallo 2026 coinciden con los filtros y quedan fuera de los totales: se suman con «Incluir 2026».")

    pestanas = st.tabs(["Territorio", "Instituciones", "Evolución", "Colaboración", "Postulaciones"])

    # -------- territorio
    with pestanas[0]:
        base = X.filtrar(h, f, territorio=False)
        if f.macrozona:
            base = base[base["macrozona"].eq(f.macrozona)]
        regs = X.por_region(base)
        titulo(X.titulo_territorio(regs, f))
        metrica = st.segmented_control("Métrica", ["Proyectos", "Monto real", "Monto nominal"], default="Proyectos", key="x_ter", label_visibility="collapsed") or "Proyectos"
        col_valor = {"Proyectos": "proyectos", "Monto real": "real", "Monto nominal": "nominal"}[metrica]
        fmt = (lambda v: numero(v)) if metrica == "Proyectos" else (lambda v: f"${numero(v, 1)} mil mill.")
        eje = "Proyectos" if metrica == "Proyectos" else "Miles de millones de pesos" + (f" de {meta['deflactores']['base']}" if metrica == "Monto real" else "")
        izq, der = st.columns([1.35, 1])
        with izq:
            st.markdown("**Por región, de norte a sur**")
            barras = pd.DataFrame({
                "nombre": [X.nombre_region(r) for r in regs["region"]],
                "valor": regs[col_valor] if metrica == "Proyectos" else regs[col_valor] / 1e9,
                "proyectos": regs["proyectos"], "id": regs["region"],
            })
            if len(barras):
                evento = st.altair_chart(
                    graficos.barras(barras, "Región", formato=fmt, titulo_x=eje, seleccion="reg",
                                    principal=lambda i, fila: not f.region or fila["id"] == f.region),
                    width="stretch", theme=None, on_select="rerun", key=f"g_reg_{f.macrozona}_{f.region}_{metrica}",
                )
                elegido = _clic(evento, "reg")
                if elegido:
                    st.session_state["_x_reg"] = (elegido, regs.loc[regs["region"].eq(elegido), "macrozona"].iloc[0])
                    st.rerun()
            st.caption("Clic en una región para filtrarla (otro clic la suelta).")
        with der:
            st.markdown("**Por macrozona**")
            macs = X.por_macrozona(X.filtrar(h, f, territorio=False))
            bm = pd.DataFrame({
                "nombre": [MACROZONA.get(m, m) for m in macs["macrozona"]],
                "valor": macs[col_valor] if metrica == "Proyectos" else macs[col_valor] / 1e9,
                "proyectos": macs["proyectos"], "id": macs["macrozona"],
            })
            if len(bm):
                evento = st.altair_chart(
                    graficos.barras(bm, "Macrozona", formato=fmt, titulo_x=eje, seleccion="mac",
                                    principal=lambda i, fila: not f.macrozona or fila["id"] == f.macrozona),
                    width="stretch", theme=None, on_select="rerun", key=f"g_mac_{f.macrozona}_{metrica}",
                )
                elegida = _clic(evento, "mac")
                if elegida:
                    st.session_state["_x_mac"] = elegida
                    st.rerun()
            st.caption("Macrozonas según ANID: Coquimbo en Centro, O'Higgins en Centro Sur y la RM aparte.")
        t = _montos_en(regs).assign(pct=regs["pct"].round(1), Región=[X.nombre_region(r) for r in regs["region"]], Macrozona=[MACROZONA.get(m, m) for m in regs["macrozona"]])
        t = t.rename(columns={"proyectos": "Proyectos", "pct": "% " + ("de la macrozona" if f.macrozona else "del país"), "nominal": "Monto nominal (millones)", "real": f"Monto real (millones de {meta['deflactores']['base']})"})
        tabla(t.sort_values("Proyectos", ascending=False), "regiones", {"Región": False, "Macrozona": False, "Proyectos": 0, t.columns[t.columns.str.startswith("% ")][0]: 1, "Monto nominal (millones)": 0, f"Monto real (millones de {meta['deflactores']['base']})": 0})

    # -------- instituciones
    with pestanas[1]:
        ins = X.por_institucion(sel)
        bajada = ""
        if len(ins) > 15:
            resto = 100 * ins.iloc[15:]["proyectos"].sum() / cif.proyectos if cif.proyectos else 0
            bajada = f"Participan **{numero(len(ins))} instituciones**; fuera de las 15 primeras quedan {numero(len(ins) - 15)}, con el {numero(resto)}% de los proyectos."
        titulo(X.titulo_instituciones(ins, cif.proyectos), bajada)
        metrica = st.segmented_control("Métrica", ["Proyectos", "Monto real"], default="Proyectos", key="x_ins", label_visibility="collapsed") or "Proyectos"
        if len(ins):
            orden = ins.sort_values("real" if metrica == "Monto real" else "proyectos", ascending=False).head(15)
            b = pd.DataFrame({
                "nombre": orden["institucion"], "proyectos": orden["proyectos"],
                "valor": orden["proyectos"] if metrica == "Proyectos" else orden["real"] / 1e9,
            })
            st.altair_chart(
                graficos.barras(b, "Institución", formato=(lambda v: numero(v)) if metrica == "Proyectos" else (lambda v: f"${numero(v, 1)} mil mill."),
                                titulo_x="Proyectos" if metrica == "Proyectos" else f"Miles de millones de pesos de {meta['deflactores']['base']}",
                                principal=lambda i, fila: True),
                width="stretch", theme=None,
            )
        buscar = st.text_input("Buscar institución", key="x_buscar", placeholder="Escribe parte del nombre…")
        t = _montos_en(ins).assign(pct=ins["pct"].round(1))
        if buscar:
            t = t[t["institucion"].str.contains(buscar, case=False, regex=False)]
        t = t.rename(columns={"institucion": "Institución", "proyectos": "Proyectos", "pct": "% del total", "nominal": "Monto nominal (millones)", "real": f"Monto real (millones de {meta['deflactores']['base']})"})
        st.caption(f"{numero(len(t))} instituciones" + (" que coinciden con la búsqueda." if buscar else "."))
        tabla(t, "instituciones", {"Institución": False, "Proyectos": 0, "% del total": 1, "Monto nominal (millones)": 0, f"Monto real (millones de {meta['deflactores']['base']})": 0}, alto=420)

    # -------- evolución
    with pestanas[2]:
        tope = f.hasta_efectivo if f.incluir_2026 else ANIO_MAX
        serie = X.por_anio(X.filtrar(h, f, anios=False), ANIO_MIN, tope)
        titulo(X.titulo_evolucion(serie, f), "Las series muestran 1982 en adelante con los mismos filtros; la franja marca el período elegido.")
        st.markdown("**Proyectos adjudicados por año**")
        st.altair_chart(
            graficos.lineas(pd.DataFrame({"anio": serie["anio"], "valor": serie["proyectos"], "serie": "Proyectos"}),
                            (f.desde, f.hasta_efectivo), "Proyectos por año", lambda v: f"{numero(v)} proyectos", dominio=(ANIO_MIN, tope)),
            width="stretch", theme=None,
        )
        cab1, cab2 = st.columns([3, 2], vertical_alignment="center")
        cab1.markdown("**Monto adjudicado por año, miles de millones**")
        moneda = cab2.segmented_control("Moneda", [f"Real (pesos de {meta['deflactores']['base']})", "Nominal"], default=f"Real (pesos de {meta['deflactores']['base']})", key="x_evo", label_visibility="collapsed") or "Real"
        columna = "nominal" if moneda == "Nominal" else "real"
        montos = pd.DataFrame({"anio": serie["anio"], "valor": serie[columna] / 1e9, "serie": "Monto"}).dropna()
        st.altair_chart(
            graficos.lineas(montos, (f.desde, f.hasta_efectivo), "Miles de millones de pesos", lambda v: f"${numero(v, 1)} mil millones", dominio=(ANIO_MIN, tope)),
            width="stretch", theme=None,
        )
        st.caption("El monto real lleva todo a pesos de 2010 con el IPC anual; 2026 no tiene IPC cerrado y queda sin monto real.")

    # -------- colaboración
    with pestanas[3]:
        pares, nombres, proyectos_co = colaboracion()
        pe = X.pares_en(pares, f.desde, f.hasta_efectivo)
        con_socios = int(proyectos_co[proyectos_co["anno_fallo"].between(f.desde, f.hasta_efectivo)]["codigo_proyecto"].nunique())
        titulo(
            X.titulo_colaboracion(pe, nombres, f),
            f"**{numero(con_socios)}** proyectos con instituciones asociadas en {f.periodo()}. En esta base la región es la de la "
            "institución, no la del proyecto: aquí sólo filtran los años.",
        )
        izq, der = st.columns([1.2, 1])
        with izq:
            st.markdown("**Pares con más proyectos en común**")
            t = pe.head(40).assign(
                **{"Institución A": lambda d: [titular(nombres.get(k, k)) for k in d["a"]],
                   "Institución B": lambda d: [titular(nombres.get(k, k)) for k in d["b"]]}
            ).rename(columns={"proyectos": "Proyectos en común"})
            tabla(t, "colaboracion", {"Institución A": False, "Institución B": False, "Proyectos en común": 0}, alto=420)
        with der:
            st.markdown("**Instituciones con más socios distintos**")
            so = X.socios(pe).head(12)
            if len(so):
                st.altair_chart(
                    graficos.barras(pd.DataFrame({"nombre": [titular(nombres.get(k, k)) for k in so["clave"]], "valor": so["socios"]}),
                                    "Institución", formato=lambda v: numero(v), titulo_x="Instituciones socias distintas", principal=lambda i, fila: True),
                    width="stretch", theme=None,
                )

    # -------- postulaciones
    with pestanas[4]:
        po = postulaciones()
        pf = X.filtrar(po, f)
        t = X.tasa(pf)
        titulo(X.titulo_postulaciones(t, f), "Sólo concursos de proyectos, sin becas. No hay tasa por institución: las postulaciones no adjudicadas no la traen.")
        izq, der = st.columns([1.2, 1])
        with izq:
            st.markdown("**Tasa de adjudicación por año**")
            porano = X.tasa_por(pf, "anno_fallo")
            if len(porano):
                st.altair_chart(
                    graficos.lineas(pd.DataFrame({"anio": porano["anno_fallo"], "valor": porano["tasa"], "serie": "Tasa"}),
                                    (max(f.desde, 2016), min(f.hasta_efectivo, ANIO_MAX)), "% de postulaciones adjudicadas", lambda v: f"{numero(v, 1)}%", dominio=(2016, ANIO_MAX), alto=240),
                    width="stretch", theme=None,
                )
        with der:
            st.markdown("**Tasa por región**")
            todas = X.filtrar(po, f, territorio=False)
            total = X.tasa(todas)
            reg = X.tasa_por(todas, "region", minimo=30)
            orden = {r: i for i, r in enumerate(X.ORDEN_REGIONES)}
            reg = reg[reg["region"].isin(X.ORDEN_REGIONES)].assign(_o=lambda d: d["region"].map(orden)).sort_values("_o")
            if len(reg):
                macro_de = h.groupby("region")["macrozona"].agg(lambda s: s.mode().iloc[0]).to_dict()
                st.altair_chart(
                    graficos.barras(
                        pd.DataFrame({"nombre": [X.nombre_region(r) for r in reg["region"]], "valor": reg["tasa"], "id": reg["region"]}),
                        "Región", formato=lambda v: f"{numero(v, 1)}%", titulo_x="% de postulaciones adjudicadas",
                        principal=lambda i, fila: (fila["id"] == f.region) if f.region else (macro_de.get(fila["id"]) == f.macrozona if f.macrozona else True),
                        linea=(total["tasa"], f"Todas: {numero(total['tasa'], 1)}%") if total else None,
                    ),
                    width="stretch", theme=None,
                )
                st.caption("La línea naranja es la tasa de todas las regiones con los mismos filtros (sin el territorial).")

    with st.expander("Cómo leer estas cifras"):
        st.markdown(
            f"""
- **Proyecto** = un código adjudicado en un año (par código · año). Los totales cuentan cada proyecto una vez aunque tenga varias filas; en el histórico hay {numero(meta['hecho']['filas'])} filas, {numero(meta['hecho']['codigos'])} códigos y {numero(meta['hecho']['pares_codigo_anio'])} proyectos.
- **Monto nominal** = pesos de cada año. **Monto real** = pesos de {meta['deflactores']['base']}, con el IPC anual de Chile ({meta['deflactores']['fuente']}).
- **Región** = de ejecución, según ANID. Un proyecto con filas en dos regiones cuenta en ambas al repartir por región, pero una sola vez en los totales.
- **2026** viene apagado: la base declara el corte en 2025 y el año no tiene IPC cerrado.
- **Colaboración**: la región de esa base es la de la institución, no la del proyecto; por eso ahí sólo filtran los años.
- **Postulaciones**: sólo concursos de proyectos (sin becas), desde 2016. No hay tasa por institución.
"""
        )
    st.caption(f"Datos: ANID-GITHUB (CC0) · corte {corte} · manifiesto {meta['corte']['sha256_manifiesto'][:12]}… · la URL guarda estos filtros.")


main()
