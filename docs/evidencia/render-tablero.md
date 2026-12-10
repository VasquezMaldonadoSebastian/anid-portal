# Verificación del render del tablero (Fase 3)

**Generado por** `scripts/verificar-render.py` (ejecuta las páginas de `src/tablero/` con `streamlit.testing.v1.AppTest`; el navegador de este entorno bloquea `localhost`).

**Resultado: 30 de 30 verificaciones en verde.**

| Verificación | Resultado | Detalle |
|---|---|---|
| explorador: corre sin excepción | OK |  |
| explorador: las 5 pestañas | OK | Territorio · Instituciones · Evolución · Colaboración · Postulaciones |
| explorador: un título que afirma algo por pestaña | OK | Metropolitana ejecuta el 52% de los proyectos del país en 20 | La Universidad de Chile ejecuta el 15% de los proyectos; las | Entre 2016 y 2025 se adjudicaron en promedio 1.949 proyectos | La Universidad de Chile y la Pontificia Universidad Católica | De 68.133 postulaciones a proyectos entre 2016 y 2025, se ad |
| explorador: proyectos = pares distintos del modelo | OK | 19.493 vs 19.493 |
| explorador: monto nominal = suma del modelo | OK | $2,85 billones |
| explorador: monto real = suma del modelo | OK | $1,87 billones |
| explorador: instituciones = claves del modelo | OK | 698 |
| explorador: el título de Territorio es el de explorar.py | OK | Metropolitana ejecuta el 52% de los proyectos del país en 2016–2025, seguida de Valparaíso (12%). |
| explorador: 2026 apagado al abrir | OK |  |
| explorador: con 2026 el total sube y se avisa | OK | 21.084 vs 21.084 |
| explorador: el filtro mac mueve el total | OK | 2.049 vs 2.049 |
| explorador: el filtro sub mueve el total | OK | 2.842 vs 2.842 |
| explorador: el filtro prog mueve el total | OK | 2.144 vs 2.144 |
| explorador: la macrozona acota las regiones | OK | Todas · Arica y Parinacota · Tarapacá · Antofagasta · Atacama |
| explorador: el reparto territorial es de la macrozona | OK | Antofagasta ejecuta el 56% de los proyectos de la Macrozona Norte en 2016–2025, seguida de Arica y Parinacota (20%). |
| explorador: con región elegida, el título habla de ella | OK | Antofagasta ejecutó 555 proyectos en 2016–2025: el 55,6% de la Macrozona Norte con estos filtros. |
| explorador: «Limpiar filtros» vuelve al inicio | OK |  |
| explorador: sin asteriscos de Markdown dentro de HTML | OK |  |
| explorador: «Cómo leer estas cifras» presente | OK |  |
| explorador: corte y manifiesto en el pie | OK |  |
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
