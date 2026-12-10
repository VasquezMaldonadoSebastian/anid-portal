"""Relato de la ficha: cifras de una entidad en un período y las frases que las cuentan.

Funciones puras sobre `outputs/fichas.json` (ver `modelo/fichas.py`): no dependen de Streamlit, así
que cada frase se prueba contra el modelo en `tests/test_relato.py`.

Tono: descriptivo. Las frases dicen qué muestran las cifras («pesa 5,9 puntos más que en
Antofagasta»), no juzgan. Las comparaciones son siempre contra la referencia que eligió el lector.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

REGION = {
    "ARICA Y PARINACOTA": "Arica y Parinacota", "TARAPACA": "Tarapacá", "ANTOFAGASTA": "Antofagasta",
    "ATACAMA": "Atacama", "COQUIMBO": "Coquimbo", "VALPARAISO": "Valparaíso", "METROPOLITANA": "Metropolitana",
    "OHIGGINS": "O'Higgins", "MAULE": "Maule", "NUBLE": "Ñuble", "BIOBIO": "Biobío", "ARAUCANIA": "La Araucanía",
    "LOS RIOS": "Los Ríos", "LOS LAGOS": "Los Lagos", "AYSEN": "Aysén", "MAGALLANES": "Magallanes",
    "EXTRANJERO": "Extranjero", "MULTIREGIONAL": "Multirregional", "SIN INFORMACION": "Sin información",
}
MACROZONA = {"NORTE": "Norte", "CENTRO": "Centro", "RM": "Metropolitana", "CENTRO SUR": "Centro Sur", "SUR": "Sur", "AUSTRAL": "Austral"}
AREA = {
    "CIENCIAS NATURALES": "Ciencias naturales", "INGENIERIA Y TECNOLOGIA": "Ingeniería y tecnología",
    "CIENCIAS MEDICAS Y DE LA SALUD": "Ciencias médicas y de la salud", "CIENCIAS AGRICOLAS": "Ciencias agrícolas",
    "CIENCIAS SOCIALES": "Ciencias sociales", "HUMANIDADES": "Humanidades", "MULTIDISCIPLINARIO": "Multidisciplinario",
}
PROGRAMA = {
    "FONDECYT": "FONDECYT", "FONDEF": "FONDEF", "PCI": "Cooperación internacional (PCI)", "ASTRONOMIA": "Astronomía",
    "EXPLORA": "Explora", "PAI": "Inserción (PAI)", "PROGRAMA BICENTENARIO DE CIENCIA Y TECNOLOGIA": "Bicentenario de CyT",
    "FONIS": "FONIS", "FONDEQUIP": "FONDEQUIP", "CORFO": "CORFO", "OTROS": "Otros programas",
}
_ACENTOS = {
    "CATOLICA": "Católica", "CONCEPCION": "Concepción", "TECNICA": "Técnica", "VALPARAISO": "Valparaíso",
    "CIENTIFICOS": "Científicos", "CIENTIFICO": "Científico", "INVESTIGACION": "Investigación", "AUTONOMA": "Autónoma",
    "TECNOLOGICA": "Tecnológica", "TARAPACA": "Tarapacá", "EDUCACION": "Educación", "INFORMACION": "Información",
    "ANDRES": "Andrés", "BOLIVAR": "Bolívar", "TOMAS": "Tomás", "HENRIQUEZ": "Henríquez", "PUBLICOS": "Públicos",
    "FUNDACION": "Fundación", "BIOLOGICAS": "Biológicas", "ECONOMICAS": "Económicas", "GEOLOGICO": "Geológico",
    "MINERIA": "Minería", "ENERGIA": "Energía", "INNOVACION": "Innovación", "AGRICOLA": "Agrícola", "ANTARTICO": "Antártico",
    "IBANEZ": "Ibáñez", "BIOBIO": "Biobío", "BIO-BIO": "Bío-Bío", "ESTADISTICA": "Estadística", "POLITICAS": "Políticas",
    "OCEANOGRAFICAS": "Oceanográficas", "GENOMICA": "Genómica", "FISICA": "Física", "QUIMICA": "Química",
    "MATEMATICA": "Matemática", "MATEMATICAS": "Matemáticas", "ECOLOGIA": "Ecología", "BIOLOGIA": "Biología",
    "ELECTRONICA": "Electrónica", "GEOFISICA": "Geofísica", "ASTROFISICA": "Astrofísica",
    "BIOTECNOLOGIA": "Biotecnología", "BIOTECNOLOGICA": "Biotecnológica", "BIOTECNOLOGICO": "Biotecnológico",
    "CONSERVACION": "Conservación", "ACUSTICA": "Acústica", "TECNOLOGIA": "Tecnología", "TECNOLOGICO": "Tecnológico",
    "OCEANOGRAFIA": "Oceanografía", "AGRONOMICA": "Agronómica", "MEDICA": "Médica", "MEDICAS": "Médicas",
    "CLINICA": "Clínica", "CIENTIFICA": "Científica", "QUIMICAS": "Químicas", "FISICAS": "Físicas",
    "PUBLICA": "Pública", "ECONOMIA": "Economía", "GEOGRAFIA": "Geografía", "ARQUEOLOGIA": "Arqueología",
    "MARIA": "María", "JOSE": "José", "PEREZ": "Pérez", "GONZALEZ": "González", "RIOS": "Ríos",
    "ARAUCANIA": "Araucanía", "AYSEN": "Aysén", "NUBLE": "Ñuble",
}
_SIGLAS = {"INIA", "CECS", "CEAZA", "CIEP", "USACH", "UTEM", "INACH", "CONICYT", "ESO"}
_FORMAS = {"SPA": "SpA", "S.A.": "S.A.", "LTDA": "Ltda.", "LTDA.": "Ltda."}
_MENORES = {"de", "la", "del", "y", "e", "en", "los", "las", "el", "para"}
# Nombres propios que llevan el artículo en mayúscula («Universidad de La Frontera»).
_ARTICULO_PROPIO = ("La Frontera", "La Serena", "Los Lagos", "Los Andes", "Las Condes", "La Araucanía", "Los Ríos")


# ---------------------------------------------------------------- formato


def numero(valor, decimales: int = 0) -> str:
    """Formato chileno (miles con punto, decimales con coma); nulo → «—»."""
    if valor is None or valor != valor:
        return "—"
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", " ").replace(".", ",").replace(" ", ".")


def titular(nombre: str) -> str:
    """«UNIVERSIDAD CATOLICA DE TEMUCO» → «Universidad Católica de Temuco»."""
    palabras = []
    for i, w in enumerate(nombre.split()):
        limpia = re.sub(r"[^A-ZÑ-]", "", w)
        if re.fullmatch(r"\(.*\)", w) or w in _SIGLAS:
            palabras.append(w)
        elif w in _FORMAS:
            palabras.append(_FORMAS[w])
        elif limpia in _ACENTOS:
            palabras.append(w.replace(limpia, _ACENTOS[limpia]))
        elif i and w.lower() in _MENORES:
            palabras.append(w.lower())
        else:
            palabras.append(w[:1].upper() + w[1:].lower())
    texto = " ".join(palabras)
    for propio in _ARTICULO_PROPIO:
        texto = texto.replace(f"de {propio.lower().split()[0]} {propio.split()[1]}", f"de {propio}")
    return texto


# ---------------------------------------------------------------- entidades


class Fichas:
    """Envoltorio de `fichas.json` con nombres legibles y sumas por período."""

    def __init__(self, datos: dict) -> None:
        self.datos = datos
        self.por_id = {e["id"]: e for e in datos["entidades"]}
        self.anio_min, self.anio_max = datos["anios"]
        self.areas = datos["areas"]
        self.programas = datos["programas"]

    def __contains__(self, ident: str) -> bool:
        return ident in self.por_id

    def __getitem__(self, ident: str) -> dict:
        return self.por_id[ident]

    def ids(self, tipo: str) -> list[str]:
        ids = [e["id"] for e in self.datos["entidades"] if e["tipo"] == tipo]
        return sorted(ids, key=lambda i: self.nombre(i)) if tipo == "institucion" else ids

    def nombre(self, ident: str) -> str:
        if ident == "pais":
            return "Chile"
        tipo, _, clave = ident.partition(":")
        if tipo == "m":
            return f"Macrozona {MACROZONA.get(clave, clave.title())}"
        if tipo == "r":
            return REGION.get(clave, clave.title())
        return titular(self.datos["instituciones"].get(clave) or re.sub(r"^(RUT|NOMBRE):", "", clave))

    def articulo(self, ident: str) -> str:
        """El nombre listo para ir dentro de una frase: «la Macrozona Sur», «la Universidad de…»."""
        n = self.nombre(ident)
        if ident.startswith("m:"):
            return f"la {n}"
        return con_articulo(n) if ident.startswith("i:") else n

    def descripcion(self, ident: str) -> str:
        e = self[ident]
        if e["tipo"] == "pais":
            return "Todo el país"
        if e["tipo"] == "macrozona":
            return "Macrozona · regiones: " + ", ".join(REGION[r] for r in e["regiones"])
        if e["tipo"] == "region":
            return "Región · " + self.nombre(e["padre"])
        principal = e.get("region_principal")
        return "Institución" + (f" · ejecuta principalmente en {REGION.get(principal, principal)}" if principal else "")

    # -- sumas por período --------------------------------------------------------------------

    @staticmethod
    def _anios(a: int, b: int):
        return (str(x) for x in range(a, b + 1))

    def suma(self, ident: str, a: int, b: int, k: int):
        valores = [self[ident]["y"][y][k] for y in self._anios(a, b) if y in self[ident]["y"]]
        valores = [v for v in valores if v is not None]
        if k == 1:
            return float(sum(valores)) if valores else None
        return int(sum(valores))

    def proyectos(self, ident: str, a: int, b: int) -> int:
        return self.suma(ident, a, b, 0)

    def monto(self, ident: str, a: int, b: int) -> float | None:
        """Monto real en millones de pesos del año base."""
        return self.suma(ident, a, b, 1)

    def pct_mujeres(self, ident: str, a: int, b: int) -> float | None:
        m, h = self.suma(ident, a, b, 2), self.suma(ident, a, b, 3)
        return 100 * m / (m + h) if m + h else None

    def participacion(self, ident: str, a: int, b: int) -> float | None:
        pais = self.proyectos("pais", a, b)
        return 100 * self.proyectos(ident, a, b) / pais if pais else None

    def vector(self, ident: str, campo: str, a: int, b: int) -> list[int]:
        n = len(self.areas if campo == "a" else self.programas)
        total = [0] * n
        for y in self._anios(a, b):
            for i, v in enumerate(self[ident][campo].get(y, [0] * n)):
                total[i] += v
        return total

    def subs(self, ident: str, a: int, b: int) -> list[tuple[str, int]]:
        filas = [(k, sum(ser.get(y, 0) for y in self._anios(a, b))) for k, ser in self[ident]["s"].items()]
        return sorted([f for f in filas if f[1] > 0], key=lambda f: -f[1])

    def tasa(self, ident: str, a: int, b: int) -> dict | None:
        t = self[ident].get("t")
        if not t:
            return None
        post = sum(t[y][0] for y in self._anios(a, b) if y in t)
        adj = sum(t[y][1] for y in self._anios(a, b) if y in t)
        return {"postulaciones": post, "adjudicadas": adj, "tasa": 100 * adj / post} if post else None


def con_articulo(nombre: str) -> str:
    """«Universidad de Chile» → «la Universidad de Chile»; «Centro de…» → «el Centro de…»."""
    if re.match(r"(Universidad|Pontificia|Fundación|Corporación|Comisión|Academia|Facultad)\b", nombre):
        return f"la {nombre}"
    if re.match(r"(Instituto|Centro|Servicio|Consorcio|Museo|Observatorio)\b", nombre):
        return f"el {nombre}"
    return nombre


def mayuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def porcentajes(valores: list[int]) -> list[float]:
    total = sum(valores)
    return [100 * v / total if total else 0.0 for v in valores]


def previo(a: int, b: int, anio_min: int) -> tuple[int, int] | None:
    """El tramo de igual duración inmediatamente anterior, si cabe en la serie."""
    largo = b - a + 1
    return (a - largo, a - 1) if a - largo >= anio_min else None


# ---------------------------------------------------------------- cifras y frases


@dataclass
class Cifras:
    proyectos: int
    monto: float | None  # millones de pesos del año base
    participacion: float | None
    mujeres: float | None
    previo: tuple[int, int] | None
    var_proyectos: float | None  # %
    var_monto: float | None  # %
    var_participacion: float | None  # puntos
    var_mujeres: float | None  # puntos


def cifras(F: Fichas, ident: str, a: int, b: int) -> Cifras:
    p, m, s, mu = F.proyectos(ident, a, b), F.monto(ident, a, b), F.participacion(ident, a, b), F.pct_mujeres(ident, a, b)
    pv = previo(a, b, F.anio_min)
    vp = vm = vs = vmu = None
    if pv:
        p0, m0, s0, mu0 = F.proyectos(ident, *pv), F.monto(ident, *pv), F.participacion(ident, *pv), F.pct_mujeres(ident, *pv)
        vp = 100 * (p / p0 - 1) if p0 else None
        vm = 100 * (m / m0 - 1) if m and m0 else None
        vs = s - s0 if s is not None and s0 is not None else None
        vmu = mu - mu0 if mu is not None and mu0 is not None else None
    return Cifras(p, m, s, mu, pv, vp, vm, vs, vmu)


def periodo(a: int, b: int) -> str:
    return str(a) if a == b else f"{a}–{b}"


def _sujeto(F: Fichas, ident: str, verbo_pais: str, verbo: str, inicio: bool = True) -> str:
    if ident == "pais":
        return f"ANID {verbo_pais}"
    s = F.articulo(ident)
    return f"{mayuscula(s) if inicio else s} {verbo}"


def resumen(F: Fichas, ident: str, a: int, b: int) -> str:
    c = cifras(F, ident, a, b)
    texto = f"Entre {a} y {b}, {_sujeto(F, ident, 'adjudicó', 'ejecutó', inicio=False)} **{numero(c.proyectos)} proyectos**"
    if c.monto is not None:
        texto += f" por **${numero(c.monto / 1e3)} mil millones** en pesos de {F.datos['deflactores'].get('base', 2010)}"
    texto += "." if ident == "pais" else f", el **{numero(c.participacion, 1)}%** del total nacional."
    if c.previo and c.var_proyectos is not None:
        a0, b0 = c.previo
        cambio = "se mantuvo estable" if abs(c.var_proyectos) < 2 else (
            ("aumentó " if c.var_proyectos > 0 else "disminuyó ") + f"{numero(abs(c.var_proyectos))}%"
        )
        texto += f" Respecto de {a0}–{b0}, el número de proyectos {cambio}"
        if ident != "pais" and c.var_participacion is not None:
            texto += " y su participación " + (
                "se mantuvo." if abs(c.var_participacion) < 0.3
                else f"pasó de {numero(c.participacion - c.var_participacion, 1)}% a {numero(c.participacion, 1)}%."
            )
        else:
            texto += "."
    return texto


def titulo_evolucion(F: Fichas, ident: str, a: int, b: int) -> str:
    promedio = F.proyectos(ident, a, b) / (b - a + 1)
    return (
        f"{_sujeto(F, ident, 'adjudicó', 'ejecutó')} en promedio {numero(promedio, 1 if promedio < 10 else 0)} "
        f"proyectos al año entre {a} y {b}."
    )


def filas_areas(F: Fichas, ident: str, ref: str | None, a: int, b: int) -> list[dict]:
    v = porcentajes(F.vector(ident, "a", a, b))
    r = porcentajes(F.vector(ref, "a", a, b)) if ref else None
    filas = [{"area": AREA[k], "valor": v[i], "referencia": r[i] if r else None} for i, k in enumerate(F.areas)]
    return sorted(filas, key=lambda f: -f["valor"])


def titulo_areas(F: Fichas, ident: str, ref: str | None, a: int, b: int) -> str:
    if not sum(F.vector(ident, "a", a, b)):
        return "Sin proyectos con área informada en el período."
    filas = filas_areas(F, ident, ref, a, b)
    mayor = filas[0]
    if ref:
        dif = max(filas, key=lambda f: f["valor"] - f["referencia"])
        if dif["valor"] - dif["referencia"] < 3:
            return (
                f"Su distribución por área se parece a la de {F.articulo(ref)}; la principal es "
                f"{mayor['area'].lower()} ({numero(mayor['valor'])}%)."
            )
        return (
            f"{dif['area']} pesa {numero(dif['valor'] - dif['referencia'], 1)} puntos más que en {F.articulo(ref)} "
            f"({numero(dif['valor'])}% contra {numero(dif['referencia'])}%)."
        )
    return f"{mayor['area']} es el área con más proyectos: {numero(mayor['valor'])}% del total."


def filas_programas(F: Fichas, ident: str, ref: str | None, a: int, b: int, maximo: int = 9) -> list[dict]:
    n = F.vector(ident, "g", a, b)
    v = porcentajes(n)
    r = porcentajes(F.vector(ref, "g", a, b)) if ref else None
    filas = [
        {"programa": PROGRAMA.get(k, k.title()), "clave": k, "proyectos": n[i], "valor": v[i], "referencia": r[i] if r else None}
        for i, k in enumerate(F.programas)
    ]
    filas = [f for f in filas if f["proyectos"] > 0 or (f["referencia"] or 0) > 0.5]
    filas.sort(key=lambda f: (f["clave"] == "OTROS", -f["valor"]))
    return filas[:maximo]


def titulo_programas(F: Fichas, ident: str, ref: str | None, a: int, b: int) -> str:
    filas = filas_programas(F, ident, ref, a, b)
    if not filas or not filas[0]["proyectos"]:
        return "Sin proyectos en el período elegido."
    f = filas[0]
    extra = f" ({numero(f['referencia'])}% en {F.articulo(ref)})." if ref and f["referencia"] is not None else "."
    return f"{f['programa']} concentra el {numero(f['valor'])}% de sus proyectos{extra}"


def filas_quien(F: Fichas, ident: str, a: int, b: int, maximo: int = 10) -> list[dict]:
    """Instituciones de un territorio, o regiones de una institución, con su peso en el período."""
    total = F.proyectos(ident, a, b)
    es_inst = F[ident]["tipo"] == "institucion"
    filas = []
    for clave, n in F.subs(ident, a, b)[:maximo]:
        destino = f"r:{clave}" if es_inst else f"i:{clave}"
        nombre = REGION.get(clave, titular(clave)) if es_inst else F.nombre(destino)
        filas.append({"nombre": nombre, "proyectos": n, "valor": 100 * n / total if total else 0, "id": destino if destino in F else None})
    return filas


def titulo_quien(F: Fichas, ident: str, a: int, b: int) -> str:
    filas = filas_quien(F, ident, a, b)
    if not filas:
        return "Sin proyectos en el período elegido."
    if F[ident]["tipo"] == "institucion":
        texto = f"El {numero(filas[0]['valor'])}% de sus proyectos se ejecuta en {filas[0]['nombre']}"
        return texto + (f", con presencia en {len(filas)} regiones en el período." if len(filas) > 1 else ".")
    texto = f"{mayuscula(con_articulo(filas[0]['nombre']))} ejecuta el {numero(filas[0]['valor'])}% de los proyectos"
    if len(filas) > 1:
        texto += f", seguida de {con_articulo(filas[1]['nombre'])} ({numero(filas[1]['valor'])}%)"
    return texto + "."


def titulo_mujeres(F: Fichas, ident: str, ref: str | None, a: int, b: int) -> str:
    mu = F.pct_mujeres(ident, a, b)
    if mu is None:
        return "Sin proyectos con sexo informado en el período."
    mr = F.pct_mujeres(ref, a, b) if ref else None
    extra = f" ({numero(mr)}% en {F.articulo(ref)})." if mr is not None else "."
    return f"El {numero(mu)}% de sus proyectos de {periodo(a, b)} tuvo una mujer como responsable{extra}"


def titulo_tasa(F: Fichas, ident: str, ref: str | None, a: int, b: int) -> str:
    if F[ident]["tipo"] == "institucion":
        return "La tasa de adjudicación sólo existe para territorios."
    t = F.tasa(ident, a, b)
    if not t:
        return "ANID publica postulaciones desde 2016: elige un período que llegue a esos años."
    tr = F.tasa(ref, a, b) if ref else None
    extra = f" ({numero(tr['tasa'])} en {F.articulo(ref)})." if tr else "."
    return f"De cada 100 postulaciones a proyectos entre {max(a, 2016)} y {b}, {numero(t['tasa'])} se adjudicaron{extra}"


# ---------------------------------------------------------------- series anuales para los gráficos


def serie_anual(F: Fichas, ident: str, metrica: str) -> list[tuple[int, float | None]]:
    """`metrica`: «proyectos», «monto» (miles de millones), «participacion» (%), «mujeres» (%), «tasa» (%)."""
    e, pais = F[ident], F["pais"]
    salida = []
    for anio in range(F.anio_min, F.anio_max + 1):
        y = str(anio)
        fila = e["y"].get(y)
        if metrica == "proyectos":
            v = fila[0] if fila else 0
        elif metrica == "monto":
            v = fila[1] / 1e3 if fila and fila[1] is not None else None
        elif metrica == "participacion":
            v = 100 * (fila[0] if fila else 0) / pais["y"][y][0] if y in pais["y"] else None
        elif metrica == "mujeres":
            v = 100 * fila[2] / (fila[2] + fila[3]) if fila and fila[2] + fila[3] >= 10 else None
        elif metrica == "tasa":
            t = (e.get("t") or {}).get(y)
            v = 100 * t[1] / t[0] if t and t[0] >= 10 else None
        else:
            raise ValueError(metrica)
        salida.append((anio, v))
    return salida
