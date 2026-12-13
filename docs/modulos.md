# Referencia técnica por módulo

> Detalle de implementación. `AGENTS.md` mantiene arquitectura y reglas; `docs/datos.md`,
> `docs/homologacion.md` y `docs/modelo.md` mantienen el porqué de los datos y del modelo. Este archivo
> mantiene el "dónde está cada cosa".

## `src/homologacion/` — reglas de homologación (Fase 1)

Funciones puras, sin estado, cada una con su cifra de control en `docs/homologacion.md` y sus tests en
`tests/`.

| Módulo | Propósito | Funciones clave |
|---|---|---|
| `fuentes.py` | catálogo de las 9 bases procesables: ruta del crudo, licencia, periodicidad y unidad de conteo | `FUENTES`, `cargar(nombre)` |
| `region.py` | 24 rótulos crudos → 16 regiones + 3 categorías (`SIN INFORMACION`, `EXTRANJERO`, `NO APLICA`) | `homologar_region()` |
| `macrozona.py` | macrozona **derivada** de la región (no copiada): Coquimbo→CENTRO, O'Higgins→CENTRO SUR, RM propia | `macrozona_de_region()` |
| `moneda.py` | rótulos de moneda y montos: miles de pesos → pesos, euros aparte, notación científica de Excel | `rotulo_moneda()`, `a_pesos()`, `a_euros()`, `es_notacion_cientifica()`, `normalizar_montos()` |
| `subdireccion.py` | subdirecciones de ANID a los valores canónicos del informe | `homologar_subdireccion()` |
| `categorias.py` | sexo y tipo de beneficiario | `homologar_sexo()`, `homologar_tipo_beneficiario()` |
| `institucion.py` | nombre normalizado y RUT: 1.749 nombres → 1.733 normalizados → 1.706 claves (alias explícitos en `modelo/instituciones.py`) | `normalizar_nombre()`, `normalizar_rut()`, `resolver_clave()` |
| `roles.py` | 65 rótulos de rol en Colaboración → 9 roles canónicos | `homologar_rol()` |
| `metricas.py` | unidades de conteo (`filas`, `codigos`, `proyectos`) y su definición | `MEDIDAS`, `UNIDADES`, `definicion()` |

Regla que atraviesa la capa: **ninguna métrica viaja sin su unidad de conteo** y ningún monto sin su
moneda.

## `src/modelo/` — modelo curado (Fase 2)

| Módulo | Propósito | Funciones clave |
|---|---|---|
| `deflactores.py` | IPC anual de Chile (Banco Mundial `FP.CPI.TOTL`, **base 2010**) y la deflactión | `cargar_deflactores()`, `Deflactores.aplicar()`, `Deflactores.factor()` |
| `proyectos.py` | el hecho: una fila por registro del histórico, 24 columnas homologadas y deflactadas | `construir_proyectos()` |
| `instituciones.py` | clave de institución (RUT si se deduce, nombre normalizado si no) y dimensión | `resolver_clave()`, `construir_dim_institucion()` |
| `colaboracion.py` | red institucional: 33.731 filas, 16.426 proyectos, roles y RUT | `construir_colaboracion()` |
| `postulaciones.py` | embudo: 139.517 filas, adjudicado/no adjudicado y tasa por región | `construir_postulaciones()`, `tasa_global()`, `tasa_por_region()` |
| `becas.py` | becas 2015-2025 (19.288 filas), sin nombres: la fuente trae personas y el modelo no las versiona | `construir_becas()` |
| `agregar.py` | **agregación por arrays** (`np.lexsort` + `iloc`), nunca búsqueda por etiqueta tras un `groupby` | `agrupar()`, `ordenar_por()` |
| `exportar.py` | escribe las 9 tablas en parquet + csv, el `_meta.json` con las medidas del hecho y `fichas.json` | `construir_todo()`, `_agregar()`, `MEDIDAS` |
| `fichas.py` | una ficha por entidad (país, 6 macrozonas, 16 regiones, instituciones con ≥15 proyectos): series anuales de proyectos, monto real, sexo, áreas, programas, instituciones/regiones y tasa → `outputs/fichas.json` | `construir_fichas()`, `escribir_fichas()` |

`agregar.py` existe por una trampa medida en este entorno (pandas 2.3.3 + numpy 2.4.6): ver la regla
R9 de `AGENTS.md` y `docs/modelo.md`.

## `src/tablero/` — tablero Streamlit (Fase 3)

| Módulo | Propósito |
|---|---|
| `app.py` | enrutador: página **Ficha** (portada) y página **Explorador** (`st.navigation`, arriba) |
| `paginas/ficha.py` | la ficha de cualquier territorio o institución: referencia, período, cifras, resumen y 6 capítulos; la selección vive en la URL |
| `paginas/explorador.py` | filtros arriba (macrozona, región, subdirección, programa, años, 2026), cuatro cifras y 5 pestañas (territorio, instituciones, evolución, colaboración, postulaciones) con títulos escritos desde las cifras, gráficos y tablas con descarga CSV; los filtros viven en la URL |
| `explorar.py` | cálculos y frases del Explorador (puros, sin Streamlit): filtros, totales exactos por par código · año, repartos, pares de colaboración y tasas |
| `relato.py` | cifras de una entidad en un período y las frases que las cuentan (puras, sin Streamlit; tono descriptivo) |
| `graficos.py` | gráficos Altair de la ficha: líneas con el período sombreado, puntos pareados y barras con marca de referencia |
| `datos.py` | carga `outputs/` (nunca los CSV crudos) y `medida_global()` (totales sin doble conteo) |
| `estilo.py` | tokens únicos de color, tipografía, unidades y componentes (tarjeta, aviso, cifra de la ficha, variación) |

## `scripts/` — puerta de entrada

| Script | Qué hace |
|---|---|
| `refrescar-corte.sh` | trae o actualiza el corte a `data/crudo/` y regenera el manifiesto |
| `manifiesto.py` | cuenta filas de cada base (13 CSV) y deja `docs/evidencia/manifiesto-corte.md` |
| `cuadre_homologacion.py` | mide las reglas de homologación contra el dato real |
| `deflactores.py` | baja el IPC del Banco Mundial a `config/deflactores.csv` |
| `construir-modelo.py` | `data/crudo/` → `outputs/` (incluye `fichas.json`) |
| `exportar-fichas.py` | `outputs/*.parquet` → `outputs/fichas.json`, sin datos crudos: la ficha para cualquier otro portal |
| `comparar-cortes.py` | qué cambió ANID entre dos cortes, fila por fila → `docs/evidencia/cambios-corte.md` |
| `publicar-tablero.py` | deja `master` igual a su lista `PUBLICAR` (sólo el tablero y sus datos) desde la rama `pipeline` |
| `vigilar-anid.py` | ¿publicó ANID algo después de nuestro corte? (compara con `config/corte-anid.json`) |
| `validar-modelo.py` | 45 cifras de control → `docs/evidencia/validacion-modelo.md` |
| `verificar-render.py` | ejecuta la Ficha y el Explorador con `AppTest` y verifica el render → `docs/evidencia/render-tablero.md` |

## `tests/`

`pytest tests/` corre la suite completa (162 tests). Cubre homologación (7 archivos), el modelo y su
agregación por arrays, las fuentes y un smoke test del tablero. Los tests son la red de seguridad de las
reglas: si una regla cambia, cambia su test.
