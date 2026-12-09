# Verificación del render del tablero (Fase 3)

**Generado por** `scripts/verificar-render.py` (ejecuta las páginas de `src/tablero/` con `streamlit.testing.v1.AppTest`; el navegador de este entorno bloquea `localhost`).

**Resultado: 38 de 38 verificaciones en verde.**

| Verificación | Resultado | Detalle |
|---|---|---|
| la app corre sin excepción | OK |  |
| vista visible: Panorama territorial | OK |  |
| vista visible: Ranking institucional | OK |  |
| vista visible: Serie temporal | OK |  |
| vista visible: Ficha de institución | OK |  |
| vista visible: Red de colaboración y embudo de postulaciones | OK |  |
| las 5 pestañas principales están montadas | OK | 🗺️ Panorama territorial · 🏛️ Ranking institucional · 📈 Serie temporal · 🔎 Ficha de institución · 🕸️ Red y embudo · Red de colaboración · Embudo de postulaciones |
| aviso de unidad de conteo | OK |  |
| aviso de moneda | OK |  |
| aviso de corte | OK |  |
| mención del índice de precios | OK |  |
| unidad del monto real | OK |  |
| 2026 fuera de los totales por defecto | OK |  |
| existe la casilla de 2026 | OK |  |
| casilla de 2026 apagada al abrir | OK |  |
| filas del histórico visibles | OK |  |
| claves de institución visibles | OK |  |
| filtrar por macrozona no rompe la app | OK |  |
| el filtro acota el panorama (aparece la macrozona elegida) | OK | dataframes antes=7 después=7 |
| el ranking se acota al filtro territorial | OK |  |
| interruptor nominal/real responde | OK |  |
| al incluir 2026 el aviso cambia | OK | el pie pasa a declarar que el año entra |
| el monto real de 2026 no se muestra como 0 | OK | monto real 2026 = nan |
| el total del panorama coincide con el modelo (par código · año) | OK | app=47244 · outputs/=47244 |
| panorama y ranking dan el mismo total con la misma selección | OK | panorama=47244 · ranking=47244 |
| el filtro de instrumento acota los totales | OK | sin filtro=47244 · con REGULAR=19271 |
| el filtro de instrumento queda aplicado en el panel | OK |  |
| el aviso de multirregionalidad sobrevive al filtro territorial | OK | con la institución=True · al filtrar región=True |
| el enrutador abre la Ficha como portada | OK |  |
| ficha: corre sin excepción | OK |  |
| ficha: abre en Chile, 2016–2025 | OK |  |
| ficha: tarjeta de proyectos del país = fichas.json | OK | 19.493 |
| ficha: seis capítulos con título | OK | ANID adjudicó en promedio 1.949 proyectos al año entre 2016 y 2025. · Ciencias naturales es el área con más proyectos: 36% del total. · FONDECYT concentra el 64% de sus proyectos. · La Universidad de Chile ejecuta el 15% de los proyectos, seguida de la Pontificia Universidad Católica de Chile (13%). |
| ficha: al elegir una región se compara con el país | OK |  |
| ficha: el título de áreas es el que calcula relato.py | OK | Ciencias agrícolas pesa 13,1 puntos más que en Chile (21% contra 8%). |
| ficha: la referencia cambia las frases | OK |  |
| ficha: una institución dice dónde ejecuta y que no hay tasa | OK | El 98% de sus proyectos se ejecuta en La Araucanía, con presencia en 8 regiones en el período. |
| ficha: el período se refleja en la URL | OK | {'e': 'i:RUT:87912900-1', 'ref': 'm:SUR', 'd': '2021', 'h': '2025'} |
