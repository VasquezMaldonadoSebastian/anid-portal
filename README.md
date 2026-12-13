# ANID-Portal

Tablero de los **proyectos adjudicados por ANID** (ex CONICYT, 1982 → hoy) para cualquier territorio
o institución de Chile, construido sobre los repositorios públicos de
[`ANID-GITHUB`](https://github.com/ANID-GITHUB).

**Tablero publicado:** <https://dashboardanid.streamlit.app/>

> **Esta es la rama `pipeline`**: el proyecto completo (homologación, modelo, scripts, tests, documentación y
> evidencia). La rama `master` es la vitrina del portafolio y contiene **sólo lo necesario para ejecutar el
> tablero**; se genera desde aquí con `py -3.11 scripts/publicar-tablero.py` (ver «Despliegue»).

## Qué ofrece

- **Ficha** (portada): elige el país, una macrozona, una de las 16 regiones o una de las 87
  instituciones con historia suficiente; compárala con otra y elige el período. Las cifras, el resumen
  y los títulos de los seis capítulos se escriben solos desde los datos, en tono descriptivo. La URL
  guarda la selección para compartirla.
- **Explorador**: todos los proyectos con filtros que se combinan (macrozona, región, subdirección,
  programa, años) en cinco pestañas: territorio, instituciones, evolución, colaboración y
  postulaciones. Tablas con descarga CSV.
- **`outputs/fichas.json`**: las mismas fichas listas para cualquier otro portal (un observatorio
  regional, el sitio de una universidad, un gobierno regional), sin necesidad de Python. La estructura
  está documentada en [`src/modelo/fichas.py`](src/modelo/fichas.py).

Todas las cifras declaran su unidad (**proyecto** = código adjudicado en un año), los montos se muestran
en pesos de cada año y en pesos reales de 2010 (IPC del Banco Mundial), y cada corte queda trazado con
la fecha de publicación de ANID y el sha256 de sus archivos.

## Datos

| Fuente | Qué aporta | Licencia |
|---|---|---|
| `Historico-de-Proyectos-Adjudicados` | proyectos adjudicados 1982 → hoy (+ Milenio) | CC0-1.0 |
| `Colaboracion_Institucional` | instituciones asociadas a cada proyecto, con RUT | CC0-1.0 |
| `Postulaciones` | postulaciones 2016 → 2025 (tasa de adjudicación) | CC0-1.0 |
| `Becas`, `Palabras_claves` | becas y palabras clave | CC0-1.0 |
| `FONDECYT-Abstracts` | resúmenes de proyectos | sin licencia declarada: **no se usa** |

El tablero sólo lee el modelo curado de `outputs/` (versionado); los datos crudos se descargan con un
script y no se versionan. Las reglas de homologación (región, macrozona, moneda, institución, roles) y
los hallazgos del dato están en [`docs/homologacion.md`](docs/homologacion.md) y
[`docs/datos.md`](docs/datos.md).

## Uso local

Requiere Python 3.11. En Windows los comandos usan el lanzador `py -3.11`; en otros sistemas,
`python3.11`. `gh` (GitHub CLI) sólo se necesita para descargar el corte.

```bash
python -m pip install -r requirements.txt

# levantar el tablero con el modelo ya versionado
py -3.11 -m streamlit run src/tablero/app.py

# tests de reglas (los que necesitan datos crudos se saltan si no están)
py -3.11 -m pytest tests/
```

Para reconstruir todo desde los datos de ANID:

```bash
bash scripts/refrescar-corte.sh           # descarga los repositorios + manifiesto con sha256
py -3.11 scripts/construir-modelo.py      # data/crudo/ -> outputs/ (incluye fichas.json)
py -3.11 scripts/validar-modelo.py        # 45 cifras de control -> docs/evidencia/
py -3.11 scripts/verificar-render.py      # ejecuta las dos páginas con AppTest -> docs/evidencia/
```

## Cuando ANID publica un corte nuevo

```bash
py -3.11 scripts/vigilar-anid.py          # ¿publicó ANID algo después de nuestro corte?
bash scripts/refrescar-corte.sh
py -3.11 scripts/construir-modelo.py
py -3.11 scripts/comparar-cortes.py       # qué cambió, fila por fila -> docs/evidencia/cambios-corte.md
py -3.11 -m pytest tests/ -m corte        # qué cifras del acta del corte se movieron
py -3.11 scripts/validar-modelo.py
```

Si `comparar-cortes.py` explica los desvíos, se actualizan las cifras marcadas `corte` (lista en
`tests/conftest.py`) y las del validador, y se commitea `outputs/`. Un desvío que el informe no explica
es un problema del pipeline: no se actualiza la cifra, se investiga.

## Despliegue

Streamlit Community Cloud despliega la rama `master`, archivo principal `src/tablero/app.py`. `master` no se
edita a mano: después de trabajar y verificar en `pipeline` (tests, validador, render),

```bash
py -3.11 scripts/publicar-tablero.py     # deja master igual a la lista PUBLICAR del script
git push origin master                   # Streamlit Cloud redespliega
```

El script copia sólo el tablero, las tablas que lee (`proyectos`, `colaboracion`, `postulaciones`,
`_meta.json`, `fichas.json`), `.streamlit/`, la licencia y lo que está en `publicacion/` (README del
portafolio, `requirements.txt` mínimo y capturas). Lo que no está en la lista se borra de `master`.
Los tests y la vigilancia de ANID corren en local, en esta rama.

## Estructura

```text
anid-portal/
├── src/homologacion/  → reglas de normalización del dato de ANID
├── src/modelo/        → modelo curado, deflactores y fichas
├── src/tablero/       → app.py (enrutador), paginas/ (Ficha, Explorador), relato.py, explorar.py, graficos.py, estilo.py
├── outputs/           → modelo curado que consume el tablero (parquet + _meta.json + fichas.json)
├── scripts/           → descarga, manifiesto, modelo, validación, render, comparación y vigilancia
├── tests/             → reglas (pytest) y acta del corte (pytest -m corte)
├── config/            → deflactores (IPC) y publicación de ANID que entró al corte
└── docs/              → datos, homologación, modelo, módulos y evidencia de cada verificación
```

## Documentación

- [`docs/modelo.md`](docs/modelo.md): tablas, unidades de conteo, deflactores e invariantes
- [`docs/modulos.md`](docs/modulos.md): referencia por módulo
- [`DESIGN.md`](DESIGN.md): tokens y reglas de presentación
- [`MEMORIA.md`](MEMORIA.md): historial de cambios y decisiones

## Licencia

El **código** se publica bajo licencia [MIT](LICENSE). Los **datos** son de ANID, publicados bajo
CC0-1.0 en [`ANID-GITHUB`](https://github.com/ANID-GITHUB); este proyecto no es un producto oficial de ANID.
