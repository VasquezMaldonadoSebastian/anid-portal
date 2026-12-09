"""Fixtures compartidas y las dos familias de tests del proyecto.

- **Reglas** (lo que corre `pytest` a secas): el código hace lo que dice. Se mantienen verdes
  aunque ANID publique un corte nuevo, porque no dependen de cuántas filas trae.
- **Cifras del corte** (marca `corte`, se corren con `pytest -m corte`): el acta de un corte
  concreto. Afirman conteos exactos («la RM tiene 879 filas con la etiqueta 2026») y por eso
  CAMBIAN cuando ANID corrige o agrega datos. No son errores: se revisan con
  `scripts/comparar-cortes.py` y, si el cambio se explica, se actualizan las cifras.

Los tests que necesitan los datos crudos (`data/crudo/`, que no se versiona) se saltan con un
aviso cuando no están, en vez de caerse con FileNotFoundError: así la suite corre en un clon
nuevo y en la integración continua.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "src") not in sys.path:  # respaldo de la opción pythonpath de pyproject
    sys.path.insert(0, str(RAIZ / "src"))

from homologacion import cargar  # noqa: E402
from homologacion.fuentes import CRUDO  # noqa: E402

# Tests que afirman cifras exactas de un corte. Un solo lugar para verlos todos: cuando ANID
# publique, éstos son los que se espera que cambien.
CIFRAS_DEL_CORTE = {
    "test_filas_por_fuente",
    "test_total_de_filas",
    "test_la_region_cruda_sigue_teniendo_mas_etiquetas_que_regiones",
    "test_subdireccion_no_pierde_filas",
    "test_los_mixtos_no_se_reparten",
    "test_sexo_en_becas",
    "test_conteos_en_el_historico",
    "test_conteos_en_colaboracion",
    "test_colisiones_se_reportan",
    "test_sumas_por_macrozona_cuadran",
    "test_rotulos_en_el_archivo",
    "test_filas_sin_monto",
    "test_monto_metropolitano_2020_2025",
    "test_monto_nacional_2020_2025",
    "test_no_pierde_filas_en_el_historico",
    "test_region_metropolitana_cuadra_despues_de_homologar",
    "test_roles_cubren_todas_las_filas",
    "test_tres_formas_de_contar_el_historico",
    "test_postulaciones",
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        if item.originalname in CIFRAS_DEL_CORTE:
            item.add_marker(pytest.mark.corte)


def _crudo(nombre: str):
    if not CRUDO.exists():
        pytest.skip(f"faltan los datos crudos en {CRUDO}: correr bash scripts/refrescar-corte.sh")
    return cargar(nombre)


@pytest.fixture(scope="session")
def historico():
    return _crudo("historico")


@pytest.fixture(scope="session")
def becas():
    return _crudo("becas")


@pytest.fixture(scope="session")
def colaboracion():
    return _crudo("instituciones")


@pytest.fixture(scope="session")
def postulaciones():
    return _crudo("postulaciones")
