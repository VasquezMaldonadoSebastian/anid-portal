# Cambios entre cortes de ANID

**Antes:** `HEAD` · corte 2026-10-09 12:39 (hora Chile) · 49.014 filas  
**Después:** `outputs/` · corte 2026-12-09 11:35 (hora Chile) · 49.014 filas

Generado por `scripts/comparar-cortes.py`. La llave de comparación es (código, año de fallo,
institución, n.º de repetición): un proyecto que cambia de institución aparece como una fila que sale y otra que entra.

## Resumen

| Cambio | Filas |
|---|---|
| Filas que salen | 4 |
| Filas que entran | 4 |
| Filas con monto distinto | 29 |
| Filas con región distinta | 0 |

Monto nominal del país: $4.978.171,5 → $4.960.841,9 millones (**-17.329,5 millones**).

## Monto nominal por región (sólo regiones que cambian)

| Región | Diferencia (millones) |
|---|---|
| METROPOLITANA | -8.411,9 |
| MAULE | -3.786,3 |
| ANTOFAGASTA | -3.751,6 |
| ATACAMA | -626,6 |
| COQUIMBO | -591,1 |
| VALPARAISO | -162,0 |

## Los 15 cambios de monto más grandes

| Código | Año | Instrumento | Región | Antes (millones) | Después (millones) |
|---|---|---|---|---|---|
| INGE240006 | 2024 | INES - GENERO | ANTOFAGASTA | 4.167,8 | 416,8 |
| INGE240003 | 2024 | INES - GENERO | MAULE | 4.167,8 | 416,8 |
| INGE240010 | 2024 | INES - GENERO | METROPOLITANA | 4.077,8 | 407,8 |
| INGE240004 | 2024 | INES - GENERO | METROPOLITANA | 3.727,1 | 372,7 |
| 32240014 | 2024 | FONDO GEMINI | METROPOLITANA | 698,3 | 69,8 |
| 32240021 | 2024 | FONDO GEMINI | COQUIMBO | 698,3 | 69,8 |
| 32240028 | 2024 | FONDO GEMINI | ATACAMA | 696,2 | 69,6 |
| 32240002 | 2024 | FONDO GEMINI | METROPOLITANA | 628,3 | 69,8 |
| PLU240002 | 2024 | PLURALISMO | METROPOLITANA | 121,3 | 12,1 |
| 32240011 | 2024 | FONDO GEMINI | VALPARAISO | 100,0 | 10,0 |
| 32240005 | 2024 | FONDO GEMINI | VALPARAISO | 100,0 | 10,0 |
| FP220012 | 2022 | FPRC | METROPOLITANA | 80,0 | 8,0 |
| 31240063 | 2024 | FONDO ALMA | MAULE | 68,7 | 5,5 |
| 31240014 | 2024 | FONDO ALMA | VALPARAISO | 25,7 | 69,8 |
| 31240068 | 2024 | FONDO ALMA | VALPARAISO | 69,8 | 25,7 |

## Filas que salen

| Código | Año | Instrumento | Región | Monto (millones) |
|---|---|---|---|---|
| 32230003 | 2023 | FONDO GEMINI | VALPARAISO | 10,0 |
| 32230006 | 2023 | FONDO GEMINI | MAULE | 6,5 |
| 32230009 | 2023 | FONDO GEMINI | COQUIMBO | 64,3 |
| 32230026 | 2023 | FONDO GEMINI | ATACAMA | 10,0 |

## Filas que entran

| Código | Año | Instrumento | Región | Monto (millones) |
|---|---|---|---|---|
| 32230004 | 2023 | FONDO GEMINI | ATACAMA | 10,0 |
| 32230014 | 2023 | FONDO GEMINI | METROPOLITANA | 20,0 |
| 32230017 | 2023 | FONDO GEMINI | COQUIMBO | 64,3 |
| 32230023 | 2023 | FONDO GEMINI | VALPARAISO | 10,0 |

## Qué hacer con esto

1. Si los cambios se explican (ANID corrigió o agregó datos), actualizar las cifras de los tests
   marcados `corte` (lista en `tests/conftest.py`) y las de `scripts/validar-modelo.py`.
2. Si hay un desvío en `pytest -m corte` o en el validador que este informe NO explica, es un
   problema del pipeline: no se actualiza la cifra, se investiga.
