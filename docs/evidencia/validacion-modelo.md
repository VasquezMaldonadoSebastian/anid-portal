# Validación del modelo curado (Fase 2)

**Generado por** `scripts/validar-modelo.py` · **Corte:** 2026-12-09 11:35 (hora Chile) · **Deflactores:** Banco Mundial FP.CPI.TOTL (CHL) (base 2010, consulta 2026-10-09)

**Resultado: 45 de 45 cifras de control reproducidas.**

| Cifra de control | Esperado | Obtenido | Veredicto |
|---|---|---|---|
| proyectos: filas | 49.014 | 49.014 | OK |
| proyectos: códigos únicos | 48.707 | 48.707 | OK |
| proyectos: pares (código. año) | 48.835 | 48.835 | OK |
| región sin clasificar | 0 | 0 | OK |
| filas con macrozona asignada | 49.014 | 49.014 | OK |
| RM homologada | 27.213 | 27.213 | OK |
| Ñuble homologada | 57 | 57 | OK |
| filas con monto en pesos válido | 46.551 | 46.551 | OK |
| filas sin monto en pesos | 2.425 | 2.425 | OK |
| filas en euros | 38 | 38 | OK |
| RM 2020-2025: filas | 6.094 | 6.094 | OK |
| RM 2020-2025: pesos | 1.152.102.000.000 | 1.152.101.761.239.0 | OK |
| país 2020-2025: filas | 11.395 | 11.395 | OK |
| país 2020-2025: pesos | 2.077.898.000.000 | 2.077.897.869.356.0 | OK |
| montos reales calculados (años con IPC) | 44.973 | 44.973 | OK |
| montos reales nulos en 2026 | 0 | 0 | OK |
| monto nominal del país (pesos) | 4.960.841.930.916 | 4.960.841.930.916.0 | OK |
| filas con monto en notación científica | 1 | 1 | OK |
| monto real 2025 = nominal 2025 × IPC(2010)/IPC(2025) | 304.895.634.922.644 | 304.895.634.922.6439 | OK |
| colaboración: filas | 33.731 | 33.731 | OK |
| colaboración: proyectos | 16.426 | 16.426 | OK |
| colaboración: roles sin clasificar | 0 | 0 | OK |
| colaboración: RUT válidos | 2.476 | 2.476 | OK |
| postulaciones: filas | 139.517 | 139.517 | OK |
| postulaciones de proyectos (sin Capital Humano) | 68.133 | 68.133 | OK |
| adjudicadas de proyectos | 18.233 | 18.233 | OK |
| tasa de adjudicación (%) | 26.8 | 26.8 | OK |
| becas: filas | 19.288 | 19.288 | OK |
| becas: hombres | 10.269 | 10.269 | OK |
| becas: mujeres | 9.019 | 9.019 | OK |
| hecho: nombres de institución distintos | 1.749 | 1.749 | OK |
| hecho: nombres normalizados distintos | 1.733 | 1.733 | OK |
| hecho: claves de institución distintas | 1.707 | 1.707 | OK |
| invariante: ningún nombre repartido entre dos claves | 0 | 0 | OK |
| dim institución: claves del hecho presentes en la dimensión | 0 | 0 | OK |
| dim institución: nombres homónimos repartidos en claves distintas | 21 | 21 | OK |
| colaboración: RUT con más de un nombre | 373 | 373 | OK |
| colaboración: nombres con más de un RUT (ambiguos. no se adivinan) | 21 | 21 | OK |
| dim institución: claves de proyectos presentes en la dimensión | 0 | 0 | OK |
| agg_region: filas suman el hecho | 49.014 | 49.014 | OK |
| agg_region: monto suma el hecho | 4.960.841.930.916.0 | 4.960.841.930.916.0 | OK |
| agg_region: filas sin monto suman 2.425 pesos + 38 euros | 2.463 | 2.463 | OK |
| agg_region: filas sin deflactor (2026 con monto) | 1.578 | 1.578 | OK |
| agg_institucion: filas suman el hecho | 49.014 | 49.014 | OK |
| agg_institucion: monto suma el hecho | 4.960.841.930.916.0 | 4.960.841.930.916.0 | OK |

## Tamaño de las tablas entregadas

| Tabla | Filas |
|---|---|
| `proyectos` | 49.014 |
| `colaboracion` | 33.731 |
| `postulaciones` | 139.517 |
| `becas` | 19.288 |
| `dim_institucion` | 6.094 |
| `tasa_region` | 174 |
| `agg_region` | 1.820 |
| `agg_institucion` | 7.674 |
| `agg_programa` | 1.119 |

## Metadatos del corte que alimenta el pie del tablero

```json
{
  "generado": "2026-12-10 15:40 (hora Chile)",
  "corte": {
    "fecha": "2026-12-09 11:35 (hora Chile)",
    "sha256_manifiesto": "e08de9a42973104fadfa001e36517bc15ae37f004890ac39f50b261f4e74fd22"
  },
  "deflactores": {
    "fuente": "Banco Mundial FP.CPI.TOTL (CHL)",
    "fecha_consulta": "2026-10-09",
    "base": 2010,
    "anios": [
      1980,
      2025
    ]
  },
  "filas": {
    "proyectos": 49014,
    "colaboracion": 33731,
    "postulaciones": 139517,
    "becas": 19288,
    "dim_institucion": 6094,
    "tasa_region": 174,
    "agg_region": 1820,
    "agg_institucion": 7674,
    "agg_programa": 1119
  },
  "hecho": {
    "filas": 49014,
    "codigos": 48707,
    "pares_codigo_anio": 48835,
    "instituciones_clave": 1707,
    "instituciones_homonimas": 21,
    "montos_en_notacion_cientifica": 1
  },
  "tasa_adjudicacion_proyectos": {
    "postulaciones": 68133,
    "adjudicadas": 18233,
    "tasa": 26.76
  },
  "notas": [
    "monto_clp es nominal; monto_clp_real está en pesos del año base de los deflactores.",
    "2026 no tiene IPC anual cerrado: sus montos reales son nulos (el año va apagado por defecto).",
    "filas ≠ codigos ≠ proyectos: cada tarjeta del tablero declara cuál usa.",
    "montos_en_notacion_cientifica: celdas de la fuente del tipo '2E+05' que se interpretan tal como están escritas; se cuentan para que la corrección sea auditable."
  ]
}
```
