# ANID-Portal

**¿Cuánta ciencia financia ANID en cada región, macrozona o universidad de Chile, y cómo ha cambiado desde 1982?**

Tablero interactivo sobre los datos abiertos de la Agencia Nacional de Investigación y Desarrollo (ex CONICYT):
49 mil registros de proyectos adjudicados, 139 mil postulaciones y 34 mil vínculos de colaboración entre instituciones.

**▶ Ver el tablero:** <https://dashboardanid.streamlit.app/>

![Ficha de la Región del Biobío comparada con el país](capturas/ficha.png)

## Qué se puede hacer

- **Ficha** — elige el país, una de las 6 macrozonas, una de las 16 regiones o una de las 87 instituciones con
  historia suficiente; compárala con otra y elige el período. Cuatro cifras con su variación, un resumen y seis
  capítulos (evolución, áreas OCDE, instrumentos, quién ejecuta, liderazgo femenino, tasa de adjudicación)
  cuyos títulos se **escriben solos desde los datos**, en tono descriptivo. La URL guarda la selección.
- **Explorador** — todos los proyectos con filtros que se combinan (macrozona, región, subdirección, programa,
  años): territorio, instituciones, evolución, red de colaboración y postulaciones, con tablas descargables.

![Explorador con el reparto territorial](capturas/explorador.png)

## Cómo se construyó

El tablero es la última capa de un pipeline de datos que vive en la rama
[`pipeline`](https://github.com/VasquezMaldonadoSebastian/anid-portal/tree/pipeline) (código, tests y evidencia).
Lo principal:

- **Ingesta y trazabilidad.** 8 repositorios públicos de [ANID-GITHUB](https://github.com/ANID-GITHUB), 13 archivos
  CSV y 306.390 filas, descargados por script. Cada corte queda identificado por la fecha de publicación de ANID y
  el sha256 de cada archivo.
- **Homologación.** ANID escribe la misma región de cuatro formas según la época (24 rótulos → 16 regiones), mezcla
  montos en miles de pesos, euros y notación científica de Excel (`2E+05`), y nombra a una misma institución de
  varias maneras. Las instituciones se unifican por RUT cruzando con la base de colaboración: 1.749 nombres →
  1.706 claves. Todas las reglas son código versionado y testeado, no una planilla.
- **Modelo curado.** Unidad de conteo explícita (49.014 filas ≠ 48.707 códigos ≠ 48.835 proyectos), montos
  nominales y reales con el IPC anual del Banco Mundial (base 2010), y un exportador de fichas en JSON para que
  otros portales consuman los mismos indicadores.
- **Calidad.** 45 cifras de control contra el dato crudo, 181 tests de reglas y una auditoría independiente que
  encontró cinco defectos reales, todos corregidos con su test: un filtro que no filtraba, totales que contaban
  dos veces los proyectos multirregionales, un monto mil veces menor por la notación científica, entre otros.
- **Vigilancia de la fuente.** Al comparar cortes se detectó que ANID corrigió en octubre de 2026 montos que venían
  **multiplicados por 10** (InES Género 2024: de $4.168 a $417 millones por proyecto; −$17.329 millones en el total
  nacional). Un script avisa cuando ANID publica y otro lista qué cambió, fila por fila.
- **Narrativa desde los datos.** Los títulos de la Ficha y del Explorador se generan desde las cifras y hay tests
  que impiden calificativos («mejor», «rezago»): el tablero describe, no juzga.

## Ejecutar localmente

Requiere Python 3.11.

```bash
pip install -r requirements.txt
streamlit run src/tablero/app.py
```

El tablero lee sólo los datos ya procesados de `outputs/`. Para reconstruirlos desde ANID, ver la rama
[`pipeline`](https://github.com/VasquezMaldonadoSebastian/anid-portal/tree/pipeline).

## Estructura

```text
src/tablero/
├── app.py            → entrada: dos páginas con st.navigation
├── paginas/          → ficha.py y explorador.py
├── relato.py         → cifras y frases de la Ficha (funciones puras)
├── explorar.py       → cifras y frases del Explorador (funciones puras)
├── graficos.py       → gráficos Altair (un eje por gráfico, formato chileno)
├── estilo.py         → tokens de color, tipografía y componentes
└── datos.py          → carga del modelo curado
outputs/              → proyectos, colaboración y postulaciones (parquet), fichas.json y metadatos del corte
```

**Stack:** Python · pandas · Streamlit · Altair · Parquet · pytest (en `pipeline`).

## Datos y licencia

Datos de ANID publicados bajo CC0-1.0 en [ANID-GITHUB](https://github.com/ANID-GITHUB); los resúmenes de FONDECYT,
sin licencia declarada, no se usan. Este proyecto no es un producto oficial de ANID.
Código bajo licencia [MIT](LICENSE).
