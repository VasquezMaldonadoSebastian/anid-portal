# ANID-Portal

Tablero de la cartera de **proyectos adjudicados por ANID** (ex CONICYT, 1982→2026) con filtros y agrupaciones por **región, macrozona e institución**, construido sobre los 8 repositorios públicos de la cuenta [`ANID-GITHUB`](https://github.com/ANID-GITHUB): 7 de ellos con licencia CC0-1.0 y FONDECYT-Abstracts sin licencia declarada (sus abstracts no entran al tablero).

## ¿Qué incluye?

- **Ficha** (portada del tablero) — cualquier territorio o institución: el país, una macrozona, una región o una de las 87 instituciones con historia suficiente. Se elige con qué compararla y el período; las cifras y los títulos de cada capítulo se escriben solos, en tono descriptivo. La URL guarda la selección para compartirla.
- **`outputs/fichas.json`** — las mismas fichas para cualquier otro portal (DataMacroSur, el sitio de una universidad, un gobierno regional), sin Python: `py -3.11 scripts/exportar-fichas.py`.

- **Capa cruda** — los 8 repos descargados en `data/crudo/` (293.629 filas / 77 MB de CSV), sin versionar.
- **Homologación** — reglas de normalización de región, moneda, subdirección, tipo de beneficiario y roles institucionales, con tests (Fase 1 ✅).
- **Modelo curado** — `proyectos` (49.014 filas), `colaboracion`, `postulaciones`, `becas`, `dim_institucion` y 4 agregados, con unidad de conteo declarada por métrica y **43 cifras de control** en verde (Fase 2 ✅).
- **Explorador** — todos los proyectos con filtros que se combinan (macrozona, región, subdirección, programa, años): territorio, instituciones, evolución, colaboración y postulaciones, cada pestaña con un título escrito desde las cifras, tablas con descarga CSV y los filtros en la URL.

## Requisitos

- Python 3.11 (usar `py -3.11`; el `python` del PATH es un venv ajeno al proyecto y no trae pandas)
- pandas 2.3.3, openpyxl 3.1.5, streamlit 1.58, pyarrow
- `gh` CLI autenticado (solo para refrescar el corte)

## Instalación rápida

```bash
cd "C:/Repositorio Proyectos/anid-portal"
bash scripts/setup.sh

# traer o actualizar el corte + manifiesto con sha256 y fecha
bash scripts/refrescar-corte.sh

# tests de reglas (138; los que necesitan data/crudo/ se saltan si no está)
py -3.11 -m pytest tests/

# acta del corte: 27 cifras exactas que cambian cuando ANID publica
py -3.11 -m pytest tests/ -m corte

# reglas de homologación contra el dato real -> docs/evidencia/
py -3.11 scripts/cuadre_homologacion.py

# modelo curado: data/crudo/ -> outputs/ (~40 s) y sus 43 cifras de control
py -3.11 scripts/construir-modelo.py
py -3.11 scripts/validar-modelo.py

# tablero (Streamlit)
py -3.11 -m streamlit run src/tablero/app.py

# verificación del render (ejecuta la app con AppTest y deja la evidencia)
py -3.11 scripts/verificar-render.py
```

## Despliegue (Streamlit Community Cloud)

- Repositorio `VasquezMaldonadoSebastian/anid-portal`, rama `master`, **main file** `src/tablero/app.py`.
- `outputs/*.parquet` + `outputs/_meta.json` + `outputs/fichas.json` (**4,6 MB**) se versionan a propósito: son lo único que consume el tablero y así la nube no tiene que regenerar el modelo (los CSV de `outputs/` y `data/crudo/` siguen fuera de git, la app no los lee).
- Al reemplazar el corte: correr `py -3.11 scripts/construir-modelo.py` y commitear los parquet nuevos.

## Cuando ANID publica un corte nuevo

Para saber si ANID publicó algo después de nuestro corte (compara cada repositorio de
ANID-GITHUB con la publicación que entró al corte, guardada en `config/corte-anid.json`):

```bash
py -3.11 scripts/vigilar-anid.py          # "NUEVO" en los repos con publicaciones posteriores
```

Si hay novedades, para traerlas:

```bash
bash scripts/refrescar-corte.sh          # descarga + manifiesto + config/corte-anid.json
py -3.11 scripts/construir-modelo.py      # regenera outputs/
py -3.11 scripts/comparar-cortes.py       # qué cambió fila por fila -> docs/evidencia/cambios-corte.md
py -3.11 -m pytest tests/ -m corte        # qué cifras del acta se movieron
py -3.11 scripts/validar-modelo.py
```

Si `comparar-cortes.py` explica los desvíos, se actualizan las cifras marcadas `corte` (lista en
`tests/conftest.py`) y las del validador, y se commitea `outputs/`. Un desvío que el informe no
explica es un bug del pipeline: no se actualiza la cifra, se investiga.

## Estructura

```text
anid-portal/
├── data/crudo/     → clones de los 8 repos (gitignored, 137 MB)
├── outputs/        → modelo curado: parquet + csv + _meta.json (gitignored, se regenera)
├── src/            → homologacion/ (Fase 1), modelo/ (Fase 2) y tablero/ (Fase 3: app.py, paginas/, relato.py, graficos.py)
├── tests/          → tests de normalización, del agregador, del contrato de medidas y del tablero
├── scripts/        → setup, corte, manifiesto, modelo, validador y verificación del render
├── config/         → default.yaml (trackeado) + deflactores.csv (IPC, trackeado) + local.yaml (ignorado)
├── docs/           → datos.md, homologacion.md, modelo.md, modulos.md, evidencia/, plans/
├── .streamlit/     → tema del tablero (config.toml)
├── DESIGN.md       → tokens y reglas de presentación del tablero
└── logs/           → salida de ejecución (gitignored)
```

## Estado

| Componente | Estado |
|------------|--------|
| Revisión de fuentes (8 repos) | ✅ Cerrada — 293.629 filas medidas |
| `docs/datos.md` (perfilado) | ✅ Cerrado |
| `src/homologacion/` | ✅ Fase 1 — 8 reglas, 145 tests |
| Modelo curado | ✅ Fase 2 — 43/43 cifras de control |
| Tablero (Streamlit) | ✅ Fase 3 — 28/28 del render |
| Corte vigente | ✅ Publicación de ANID del 16-10-2026 · 138 reglas + 27 cifras del corte · 45/45 |
| `@revisar` independiente | ⏳ Fase 4 |

## Documentación

- [`AGENTS.md`](AGENTS.md) — contexto para agentes (8 secciones): reglas de negocio R1-R9, glosario del dominio, arquitectura, roles y flujos
- [`MEMORIA.md`](MEMORIA.md) — estado vivo, decisiones, hallazgos del dato, próximos pasos
- [`docs/datos.md`](docs/datos.md) — perfilado medido de cada base y los encadenamientos verificados
- [`docs/homologacion.md`](docs/homologacion.md) — especificación de la Fase 1 (reglas y cifras de control)
- [`docs/modelo.md`](docs/modelo.md) — esquema del modelo curado: tablas, unidades de conteo, deflactores e invariantes
- [`DESIGN.md`](DESIGN.md) — tokens y reglas de presentación del tablero
- [`docs/modulos.md`](docs/modulos.md) — referencia técnica por módulo
