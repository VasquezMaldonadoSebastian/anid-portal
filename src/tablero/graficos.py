"""Gráficos de la ficha (Altair). Un eje por gráfico, colores sólo desde `estilo.COLOR`.

La entidad elegida va siempre en `foco` y la referencia en `referencia`; las barras secundarias en
`contexto`. Las etiquetas y los tooltips llegan ya formateados en chileno (coma decimal, punto de
miles): Vega formatea en inglés. Se muestran con `theme=None` para que esta configuración mande.
"""

from __future__ import annotations

from collections.abc import Callable

import altair as alt
import pandas as pd

from tablero.estilo import COLOR, OPACIDAD_FRANJA
from tablero.relato import numero

FUENTE = '"Segoe UI", "Inter", system-ui, -apple-system, sans-serif'


# Números de los ejes en formato chileno (Vega escribe «10,000»): miles con punto, sin decimales.
EJE_CHILENO = "replace(format(datum.value, ',.0f'), regexp(',', 'g'), '.')"


def _config(grafico: alt.Chart) -> alt.Chart:
    # fit-x: el ancho se ajusta al contenedor y el alto pedido es el del área de datos (los ejes van
    # aparte). Sin esto, Streamlit descuenta los ejes del alto y un gráfico de 3 barras se aplasta.
    grafico = grafico.properties(autosize=alt.AutoSizeParams(type="fit-x", contains="padding"))
    return (
        grafico.configure(background="transparent", font=FUENTE, padding={"left": 4, "right": 8, "top": 6, "bottom": 4})
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=COLOR["tinta_suave"], titleColor=COLOR["tinta_suave"], gridColor=COLOR["borde"],
            domainColor=COLOR["borde"], tickColor=COLOR["borde"], labelFontSize=12, titleFontSize=12,
            titleFontWeight="normal", labelPadding=6,
        )
        .configure_legend(labelColor=COLOR["tinta_suave"], orient="top", title=None, labelFontSize=13, symbolSize=120)
    )


def _escala(series: list[str]) -> alt.Scale:
    return alt.Scale(domain=series, range=[COLOR["foco"], COLOR["referencia"]][: len(series)])


def lineas(
    datos: pd.DataFrame,
    periodo: tuple[int, int],
    titulo_y: str,
    formato: Callable[[float], str],
    dominio: tuple[int, int] = (1982, 2025),
    alto: int = 260,
) -> alt.Chart:
    """Serie anual (columnas: anio, valor, serie) con el período elegido sombreado.

    `formato` convierte un valor en el texto del tooltip («1.069», «41,2%»).
    """
    series = list(dict.fromkeys(datos["serie"]))
    x = alt.X(
        "anio:Q", title=None, scale=alt.Scale(domain=list(dominio), nice=False, zero=False),
        axis=alt.Axis(format="d", tickCount=min(9, dominio[1] - dominio[0]), grid=False),
    )
    franja = alt.Chart(pd.DataFrame({"a": [periodo[0] - 0.5], "b": [periodo[1] + 0.5]})).mark_rect(
        color=COLOR["foco"], opacity=OPACIDAD_FRANJA, clip=True
    ).encode(x=alt.X("a:Q", scale=alt.Scale(domain=list(dominio), nice=False, zero=False)), x2="b:Q")
    color = alt.Color("serie:N", scale=_escala(series), legend=alt.Legend() if len(series) > 1 else None)
    linea = alt.Chart(datos).mark_line(strokeWidth=2.2).encode(
        x=x, y=alt.Y("valor:Q", title=titulo_y, axis=alt.Axis(tickCount=5, labelExpr=EJE_CHILENO)), color=color
    )
    # tooltip: una fila por año con el texto de cada serie ya formateado
    ancho = datos.pivot_table(index="anio", columns="serie", values="valor", aggfunc="first").reset_index()
    columnas = {s: f"s{i}" for i, s in enumerate(series)}
    for s, c in columnas.items():
        ancho[c] = ancho[s].map(lambda v: "—" if pd.isna(v) else formato(v)) if s in ancho else "—"
    ancho = ancho[["anio", *columnas.values()]]
    cerca = alt.selection_point(nearest=True, on="pointerover", fields=["anio"], empty=False, clear="pointerout")
    ancla = alt.Chart(ancho).mark_rule(color=COLOR["tinta_suave"], strokeWidth=1).encode(
        x=x,
        opacity=alt.condition(cerca, alt.value(0.5), alt.value(0)),
        tooltip=[alt.Tooltip("anio:Q", title="Año", format="d")] + [alt.Tooltip(f"{c}:N", title=s) for s, c in columnas.items()],
    ).add_params(cerca)
    puntos = linea.mark_point(filled=True, size=60).encode(
        opacity=alt.condition(cerca, alt.value(1), alt.value(0))
    ).transform_filter(cerca)
    return _config(alt.layer(franja, linea, ancla, puntos).properties(height=alto))


def pares(datos: pd.DataFrame, nombre: str, referencia: str | None) -> alt.Chart:
    """Puntos pareados por categoría (columnas: area, valor, referencia), en % del total."""
    datos = datos.copy()
    datos["referencia"] = pd.to_numeric(datos["referencia"], errors="coerce")  # sin referencia llega como None
    orden = list(datos["area"])
    con_ref = referencia is not None and datos["referencia"].notna().any()
    datos["x_etiqueta"] = datos[["valor", "referencia"]].max(axis=1)
    datos["etiqueta"] = [
        (f"{'+' if v > r else ''}{numero(v - r, 1)} pts" if con_ref and abs(v - r) >= 3 else f"{numero(v, 1)}%")
        for v, r in zip(datos["valor"], datos["referencia"].fillna(0), strict=True)
    ]
    largo = datos.melt(id_vars=["area"], value_vars=["valor", "referencia"], var_name="tipo", value_name="pct").dropna()
    largo["serie"] = largo["tipo"].map({"valor": nombre, "referencia": referencia})
    largo["texto"] = largo["pct"].map(lambda v: f"{numero(v, 1)}%")
    series = [nombre] + ([referencia] if con_ref else [])
    y = alt.Y("area:N", sort=orden, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13, labelOverlap=False))
    escala_x = alt.Scale(zero=True, nice=True)
    capas = []
    if con_ref:
        capas.append(alt.Chart(datos).mark_rule(color=COLOR["borde"], strokeWidth=2).encode(y=y, x=alt.X("valor:Q", scale=escala_x), x2="referencia:Q"))
    capas.append(
        alt.Chart(largo).mark_circle(size=140, opacity=1, stroke="white", strokeWidth=1.5).encode(
            y=y,
            x=alt.X("pct:Q", title="% de los proyectos", scale=escala_x, axis=alt.Axis(tickCount=6)),
            color=alt.Color("serie:N", scale=_escala(series), legend=alt.Legend() if con_ref else None),
            tooltip=[alt.Tooltip("area:N", title="Área"), alt.Tooltip("serie:N", title="De"), alt.Tooltip("texto:N", title="Proyectos")],
        )
    )
    capas.append(
        alt.Chart(datos).mark_text(align="left", dx=11, fontSize=12, color=COLOR["tinta"]).encode(
            y=y, x=alt.X("x_etiqueta:Q", scale=escala_x), text="etiqueta:N"
        )
    )
    return _config(alt.layer(*capas).properties(height=34 * len(orden)))


def barras(
    datos: pd.DataFrame,
    etiqueta: str,
    referencia: str | None = None,
    seleccion: str | None = None,
    formato: Callable[[float], str] | None = None,
    titulo_x: str = "% del total",
    principal: Callable[[int, pd.Series], bool] | None = None,
    linea: tuple[float, str] | None = None,
) -> alt.Chart:
    """Barras horizontales (columnas: nombre, valor, [proyectos], [referencia], [id]).

    Por defecto `valor` es un % y la primera barra va en `foco` y el resto en `contexto`.
    - `formato`: cómo escribir cada valor (por defecto «12,3%»).
    - `principal(i, fila)`: qué barras van en `foco` (por ejemplo, la región filtrada).
    - `referencia`: nombre de la entidad cuya columna `referencia` se marca con un trazo vertical.
    - `linea`: (valor, texto) de una línea vertical común a todas las barras (p. ej. la tasa total).
    - `seleccion`: un clic en una barra devuelve su `id`.
    """
    datos = datos.copy()
    formato = formato or (lambda v: f"{numero(v, 1)}%")
    orden = list(datos["nombre"])
    datos["_principal"] = [principal(i, f) if principal else i == 0 for i, (_, f) in enumerate(datos.iterrows())]
    tiene_ref = referencia is not None and "referencia" in datos and datos["referencia"].notna().any()
    datos["x_etiqueta"] = datos[["valor", "referencia"]].max(axis=1) if tiene_ref else datos["valor"]
    datos["etiqueta"] = datos["valor"].map(lambda v: "—" if pd.isna(v) else formato(v))
    tooltip = [alt.Tooltip("nombre:N", title=etiqueta), alt.Tooltip("etiqueta:N", title="Valor" if titulo_x != "% del total" else "Del total")]
    if "proyectos" in datos:
        datos["proyectos_txt"] = datos["proyectos"].map(numero)
        tooltip.append(alt.Tooltip("proyectos_txt:N", title="Proyectos"))
    if tiene_ref:
        datos["ref_txt"] = datos["referencia"].map(lambda v: f"{numero(v, 1)}%")
        tooltip.append(alt.Tooltip("ref_txt:N", title=f"En {referencia}"))
    y = alt.Y("nombre:N", sort=orden, title=None, axis=alt.Axis(labelLimit=300, labelFontSize=13, labelOverlap=False))
    barra = alt.Chart(datos).mark_bar(cornerRadiusEnd=4, height=16, cursor="pointer" if seleccion else "default").encode(
        y=y,
        x=alt.X("valor:Q", title=titulo_x, axis=alt.Axis(tickCount=6, labelExpr=EJE_CHILENO)),
        color=alt.condition("datum._principal", alt.value(COLOR["foco"]), alt.value(COLOR["contexto"])),
        tooltip=tooltip,
    )
    if seleccion:
        barra = barra.add_params(alt.selection_point(name=seleccion, fields=["id"], on="click"))
    capas = [barra]
    if tiene_ref:
        capas.append(alt.Chart(datos).mark_tick(color=COLOR["referencia"], thickness=3, size=22).encode(y=y, x="referencia:Q", tooltip=tooltip))
    capas.append(
        alt.Chart(datos).mark_text(align="left", dx=7, fontSize=12, color=COLOR["tinta"]).encode(y=y, x="x_etiqueta:Q", text="etiqueta:N")
    )
    if linea is not None:
        valor, texto = linea
        regla = pd.DataFrame({"x": [valor], "texto": [texto]})
        capas.append(alt.Chart(regla).mark_rule(color=COLOR["referencia"], strokeWidth=1.5).encode(x="x:Q", tooltip=[alt.Tooltip("texto:N", title="")]))
        capas.append(
            alt.Chart(regla).mark_text(align="left", dx=4, dy=-6, fontSize=12, color=COLOR["referencia"]).encode(
                x="x:Q", y=alt.value(0), text="texto:N"
            )
        )
    return _config(alt.layer(*capas).properties(height=max(70, 26 * len(orden))))
