"""Verifica el render del tablero sin navegador: ejecuta el Explorador y la Ficha reales con `AppTest`.

Por qué así: la app se sirve en `localhost`, y el navegador automatizado de este entorno bloquea
direcciones internas. `streamlit.testing.v1.AppTest` ejecuta el mismo `app.py`, con sus widgets y
sus datos, y deja inspeccionar el árbol de elementos: es una verificación más fuerte que leer el
DOM, porque además permite **cambiar un filtro y volver a medir**.

Uso: py -3.11 scripts/verificar-render.py   → `docs/evidencia/render-tablero.md`
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
APP = RAIZ / "src" / "tablero" / "paginas" / "explorador.py"
FICHA = RAIZ / "src" / "tablero" / "paginas" / "ficha.py"
ENRUTADOR = RAIZ / "src" / "tablero" / "app.py"
DESTINO = RAIZ / "docs" / "evidencia" / "render-tablero.md"


def textos(app: AppTest) -> str:
    """Todo el texto visible del árbol de elementos, en un solo bloque."""
    partes: list[str] = []
    for atributo in ("title", "header", "subheader", "markdown", "caption", "text", "info", "warning", "error"):
        for elemento in getattr(app, atributo, []):
            valor = getattr(elemento, "value", None)
            if valor:
                partes.append(str(valor))
    for atributo in ("dataframe", "table", "metric"):
        for elemento in getattr(app, atributo, []):
            valor = getattr(elemento, "value", None)
            if valor is None:
                continue
            try:
                partes.append(" ".join(str(c) for c in valor.columns))
                partes.append(valor.head(25).to_string())
            except AttributeError:
                partes.append(str(valor))
    for bloque in getattr(app, "tabs", []):
        partes.append(str(getattr(bloque, "label", "")))
    return "\n".join(partes)


def chequear(nombre: str, condicion: bool, detalle: str = "") -> dict:
    return {"nombre": nombre, "ok": bool(condicion), "detalle": detalle}


def cifra(app: AppTest, etiqueta: str) -> str | None:
    """El valor visible de una cifra (Explorador o Ficha), leído del HTML que la página emite."""
    patron = re.compile(rf'<div class="et">{re.escape(etiqueta)}</div><div class="v">([^<]+)</div>')
    for elemento in app.markdown:
        encontrado = patron.search(str(getattr(elemento, "value", "") or ""))
        if encontrado:
            return encontrado.group(1)
    return None


def titulos(app: AppTest) -> list[str]:
    """Los títulos de capítulo o pestaña (texto dentro de `ficha-h2`), en orden."""
    return [re.sub(r"<[^>]+>", "", m.value.split('ficha-h2">', 1)[1].split("</div>", 1)[0]) for m in app.markdown if 'ficha-h2">' in m.value]


def main() -> int:
    resultados: list[dict] = []
    sys.path.insert(0, str(RAIZ / "src"))
    from tablero import explorar as X  # noqa: PLC0415
    from tablero.relato import numero  # noqa: PLC0415

    hecho = X.con_par(pd.read_parquet(RAIZ / "outputs" / "proyectos.parquet"))
    app = AppTest.from_file(str(APP), default_timeout=300).run()
    resultados.append(chequear("explorador: corre sin excepción", not app.exception, str(app.exception or "")))
    if app.exception:
        escribir(resultados, app)
        return 1

    etiquetas = [t.label for t in app.tabs]
    resultados.append(chequear("explorador: las 5 pestañas", etiquetas == ["Territorio", "Instituciones", "Evolución", "Colaboración", "Postulaciones"], " · ".join(etiquetas)))
    resultados.append(chequear("explorador: un título que afirma algo por pestaña", len(titulos(app)) == 5, " | ".join(t[:60] for t in titulos(app))))

    # totales contra outputs/, medidos directo (defecto D20: nunca sumando grupos)
    f = X.Filtros()
    sel = X.filtrar(hecho, f)
    c = X.cifras(sel)
    resultados.append(chequear("explorador: proyectos = pares distintos del modelo", cifra(app, "Proyectos") == numero(c.proyectos), f"{cifra(app, 'Proyectos')} vs {numero(c.proyectos)}"))
    resultados.append(chequear("explorador: monto nominal = suma del modelo", cifra(app, "Monto nominal") == X.mil_millones(c.nominal), cifra(app, "Monto nominal") or ""))
    resultados.append(chequear("explorador: monto real = suma del modelo", cifra(app, "Monto real") == X.mil_millones(c.real), cifra(app, "Monto real") or ""))
    resultados.append(chequear("explorador: instituciones = claves del modelo", cifra(app, "Instituciones") == numero(c.instituciones), cifra(app, "Instituciones") or ""))
    esperado = X.titulo_territorio(X.por_region(X.filtrar(hecho, f, territorio=False)), f)
    resultados.append(chequear("explorador: el título de Territorio es el de explorar.py", titulos(app)[0] == esperado, esperado))

    # 2026 apagado por defecto, y avisado al encenderlo
    resultados.append(chequear("explorador: 2026 apagado al abrir", app.checkbox(key="x_26").value is False))
    app.checkbox(key="x_26").check().run()
    con26 = X.cifras(X.filtrar(hecho, X.Filtros(incluir_2026=True)))
    resultados.append(chequear("explorador: con 2026 el total sube y se avisa",
                               cifra(app, "Proyectos") == numero(con26.proyectos) and any("2026 está incluido" in m.value for m in app.markdown),
                               f"{cifra(app, 'Proyectos')} vs {numero(con26.proyectos)}"))
    app.checkbox(key="x_26").uncheck().run()

    # cada filtro mueve el total (antes, el de instrumento no filtraba nada: D19)
    for clave, valor, filtro in (("x_mac", "SUR", X.Filtros(macrozona="SUR")), ("x_sub", "INVESTIGACION APLICADA", X.Filtros(subdireccion="INVESTIGACION APLICADA")),
                                 ("x_prog", "FONDEF", X.Filtros(programa="FONDEF"))):
        app.selectbox(key=clave).set_value(valor).run()
        esperado = numero(X.filtrar(hecho, filtro)["par"].nunique())
        resultados.append(chequear(f"explorador: el filtro {clave[2:]} mueve el total", cifra(app, "Proyectos") == esperado, f"{cifra(app, 'Proyectos')} vs {esperado}"))
        app.selectbox(key=clave).set_value("").run()

    # macrozona acota las regiones y el reparto se hace dentro de ella
    app.selectbox(key="x_mac").set_value("NORTE").run()
    opciones = app.selectbox(key="x_reg").options
    resultados.append(chequear("explorador: la macrozona acota las regiones", opciones[1:] == ["Arica y Parinacota", "Tarapacá", "Antofagasta", "Atacama"], " · ".join(opciones)))
    resultados.append(chequear("explorador: el reparto territorial es de la macrozona", "Macrozona Norte" in titulos(app)[0], titulos(app)[0]))
    app.selectbox(key="x_reg").set_value("ANTOFAGASTA").run()
    resultados.append(chequear("explorador: con región elegida, el título habla de ella", titulos(app)[0].startswith("Antofagasta ejecutó"), titulos(app)[0]))
    app.button[0].click().run()
    resultados.append(chequear("explorador: «Limpiar filtros» vuelve al inicio", (app.session_state.x_mac, app.session_state.x_reg) == ("", "") and cifra(app, "Proyectos") == numero(c.proyectos)))

    # avisos: uno solo, al final; ningún asterisco literal
    contenido = textos(app)
    resultados.append(chequear("explorador: sin asteriscos de Markdown dentro de HTML", "**" not in "".join(m.value for m in app.markdown if "<div" in m.value)))
    resultados.append(chequear("explorador: «Cómo leer estas cifras» presente", any(e.label == "Cómo leer estas cifras" for e in app.expander)))
    resultados.append(chequear("explorador: corte y manifiesto en el pie", "corte" in contenido and "manifiesto" in contenido))

    verificar_ficha(resultados)

    escribir(resultados, app)
    ok = sum(1 for r in resultados if r["ok"])
    print(f"{ok}/{len(resultados)} verificaciones del render en verde")
    for r in resultados:
        if not r["ok"]:
            print(f"  FALLA  {r['nombre']}  {r['detalle']}")
    print(f"escrito {DESTINO}")
    return 0 if ok == len(resultados) else 1


def titulos_ficha(app: AppTest) -> list[str]:  # alias de titulos(), lo usa verificar_ficha
    """Los títulos de capítulo de la ficha, en orden (texto dentro de `ficha-h2`)."""
    return [re.sub(r"<[^>]+>", "", m.value.split('ficha-h2">', 1)[1]) for m in app.markdown if 'ficha-h2">' in m.value]


def verificar_ficha(resultados: list[dict]) -> None:
    """La portada (Ficha): corre, cambia con la selección y sus frases salen de `outputs/fichas.json`."""
    import json  # noqa: PLC0415

    sys.path.insert(0, str(RAIZ / "src"))
    from tablero import relato  # noqa: PLC0415

    F = relato.Fichas(json.loads((RAIZ / "outputs" / "fichas.json").read_text(encoding="utf-8")))
    enrutador = AppTest.from_file(str(ENRUTADOR), default_timeout=300).run()
    resultados.append(chequear("el enrutador abre la Ficha como portada", not enrutador.exception
                               and any("ficha-titulo" in m.value for m in enrutador.markdown), str(enrutador.exception or "")))

    ficha = AppTest.from_file(str(FICHA), default_timeout=300).run()
    resultados.append(chequear("ficha: corre sin excepción", not ficha.exception, str(ficha.exception or "")))
    contenido = textos(ficha)
    resultados.append(chequear("ficha: abre en Chile, 2016–2025", ">Chile<" in contenido and "2016–2025" in contenido))
    proyectos_pais = relato.numero(F.proyectos("pais", 2016, 2025))
    resultados.append(chequear("ficha: tarjeta de proyectos del país = fichas.json", f'<div class="v">{proyectos_pais}</div>' in contenido, proyectos_pais))
    resultados.append(chequear("ficha: seis capítulos con título", len(titulos_ficha(ficha)) == 6, " · ".join(titulos_ficha(ficha))[:300]))

    ficha.selectbox(key="f_e").set_value("r:ARAUCANIA").run()
    esperado = relato.titulo_areas(F, "r:ARAUCANIA", "pais", 2016, 2025)
    resultados.append(chequear("ficha: al elegir una región se compara con el país", ficha.session_state.f_ref == "pais"))
    resultados.append(chequear("ficha: el título de áreas es el que calcula relato.py", esperado in titulos_ficha(ficha), esperado))

    ficha.selectbox(key="f_ref").set_value("m:SUR").run()
    resultados.append(chequear("ficha: la referencia cambia las frases", "Macrozona Sur" in " ".join(titulos_ficha(ficha))))

    ufro = next(i for i in F.ids("institucion") if F.datos["instituciones"].get(i[2:]) == "UNIVERSIDAD DE LA FRONTERA")
    ficha.selectbox(key="f_e").set_value(ufro).run()
    titulos = titulos_ficha(ficha)
    resultados.append(chequear("ficha: una institución dice dónde ejecuta y que no hay tasa",
                               "se ejecuta en" in titulos[3] and "sólo existe para territorios" in titulos[5], titulos[3][:120]))

    ficha.selectbox(key="f_d").set_value(2021).run()
    resultados.append(chequear("ficha: el período se refleja en la URL", ficha.query_params.get("d") in (["2021"], "2021"), str(ficha.query_params)))


def escribir(resultados: list[dict], app: AppTest) -> None:
    ok = sum(1 for r in resultados if r["ok"])
    lineas = [
        "# Verificación del render del tablero (Fase 3)",
        "",
        "**Generado por** `scripts/verificar-render.py` (ejecuta las páginas de `src/tablero/` con "
        "`streamlit.testing.v1.AppTest`; el navegador de este entorno bloquea `localhost`).",
        "",
        f"**Resultado: {ok} de {len(resultados)} verificaciones en verde.**",
        "",
        "| Verificación | Resultado | Detalle |",
        "|---|---|---|",
    ]
    for r in resultados:
        lineas.append(f"| {r['nombre']} | {'OK' if r['ok'] else 'FALLA'} | {r['detalle']} |")
    if app.exception:
        lineas += ["", "## Excepción capturada", "", "```", str(app.exception), "```"]
    DESTINO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
