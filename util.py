"""Código de apoyo de la tarea de Seguimiento de Vehículos.

Aquí vive todo lo que NO tienes que escribir: la grilla de creencias, la
densidad gaussiana del sensor, las conversiones entre celdas y coordenadas, la
lectura de los mapas y la construcción del modelo de transición.

Léelo antes de programar: la clase :class:`Belief` es la estructura que vas a
manipular en ``submission.py``.

Los nombres ``Belief``, ``pdf``, ``rowToY`` y ``colToX`` se mantienen en inglés
porque vienen del material en que se basa la tarea. Los comentarios y la
documentación están en español.

Solo se usa la biblioteca estándar de Python 3.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# --------------------------------------------------------------------------
# Constantes del mundo
# --------------------------------------------------------------------------

#: Lado de una celda de la grilla, en las unidades de distancia del simulador.
TAMANO_CELDA = 30.0

#: Desviación estándar del ruido del sensor de distancia (el "sonar").
#: Vale dos tercios del lado de una celda (TAMANO_CELDA = 30): las mediciones
#: son bien ruidosas.
SONAR_STD = 20.0

#: Carpeta con los mapas y las secuencias de mediciones.
RUTA_DATOS = Path(__file__).resolve().parent / "datos"

#: Desplazamiento (dfila, dcolumna) asociado a cada sentido de circulación.
SENTIDOS: Dict[str, Tuple[int, int]] = {
    "^": (-1, 0),   # hacia el norte (fila que disminuye)
    "v": (1, 0),    # hacia el sur
    "<": (0, -1),   # hacia el oeste
    ">": (0, 1),    # hacia el este
}

#: Carácter que marca una celda ocupada por edificios (intransitable).
BLOQUEADA = "#"

#: Pesos con que se arma el modelo de transición (ver ``modelo_de_transicion``).
PESO_QUEDARSE = 2
PESO_SENTIDO_PREFERENTE = 5
PESO_OTRO_VECINO = 1


# --------------------------------------------------------------------------
# Conversiones entre celdas de la grilla y coordenadas del mundo
# --------------------------------------------------------------------------


def rowToY(row: int) -> float:
    """Coordenada ``y`` del centro de la fila ``row``."""
    return (row + 0.5) * TAMANO_CELDA


def colToX(col: int) -> float:
    """Coordenada ``x`` del centro de la columna ``col``."""
    return (col + 0.5) * TAMANO_CELDA


def yToRow(y: float) -> int:
    """Fila de la grilla en que cae la coordenada ``y``."""
    return int(y / TAMANO_CELDA)


def xToCol(x: float) -> int:
    """Columna de la grilla en que cae la coordenada ``x``."""
    return int(x / TAMANO_CELDA)


def distancia(x1: float, y1: float, x2: float, y2: float) -> float:
    """Distancia euclidiana entre dos puntos del mundo."""
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


# --------------------------------------------------------------------------
# Densidad de la medición
# --------------------------------------------------------------------------


def pdf(mean: float, std: float, value: float) -> float:
    """Densidad de una gaussiana de media ``mean`` y desviación ``std``, en ``value``.

    Ojo con el orden de los argumentos: aunque la fórmula sea simétrica en
    ``mean`` y ``value``, el corrector comprueba que los pases en el orden
    correcto. Llámala siempre como ``util.pdf(media, desviacion, valor)`` y no
    la importes con ``from util import pdf``: el corrector sustituye
    ``util.pdf`` para hacer esa comprobación, y una referencia ya importada se
    la salta.

    Recuerda que una densidad no es una probabilidad: puede ser mayor que 1.
    Para esta tarea da lo mismo, porque el resultado se normaliza al final.
    """
    u = float(value - mean) / abs(std)
    return (1.0 / (math.sqrt(2 * math.pi) * abs(std))) * math.exp(-u * u / 2.0)


# --------------------------------------------------------------------------
# La grilla de creencias
# --------------------------------------------------------------------------


class Belief:
    """Distribución de probabilidad sobre las celdas ``(fila, columna)``.

    Guarda un número por celda: cuánto creemos que el vehículo seguido está
    ahí. Debes usar esta clase para representar tu creencia; el corrector y la
    visualización dependen de su interfaz.
    """

    def __init__(self, numRows: int, numCols: int,
                 value: Optional[float] = None) -> None:
        """Crea una grilla de ``numRows`` x ``numCols``.

        Si no se indica ``value``, la creencia inicial es uniforme sobre todas
        las celdas (incluidas las que tienen edificios: al principio no sabemos
        nada). Con ``value=0.0`` se obtiene una grilla vacía, útil para ir
        acumulando probabilidad.
        """
        self.numRows = numRows
        self.numCols = numCols
        if value is None:
            value = 1.0 / (numRows * numCols)
        self.grid: List[List[float]] = [
            [value for _ in range(numCols)] for _ in range(numRows)
        ]

    def setProb(self, row: int, col: int, p: float) -> None:
        """Fija en ``p`` la creencia de la celda ``(row, col)``."""
        self.grid[row][col] = p

    def addProb(self, row: int, col: int, delta: float) -> None:
        """Suma ``delta`` a la creencia de la celda ``(row, col)``."""
        self.grid[row][col] += delta
        assert self.grid[row][col] >= 0.0, "una creencia no puede ser negativa"

    def getProb(self, row: int, col: int) -> float:
        """Creencia actual de la celda ``(row, col)``."""
        return self.grid[row][col]

    def normalize(self) -> None:
        """Divide toda la grilla por su suma, para que sume exactamente 1."""
        total = self.getSum()
        if total <= 0.0:
            raise ValueError(
                "la creencia suma 0: no se puede normalizar. Suele pasar "
                "cuando se multiplican densidades muy pequeñas o cuando el "
                "modelo de transición deja toda la masa fuera del mapa.")
        for r in range(self.numRows):
            for c in range(self.numCols):
                self.grid[r][c] /= total

    def getNumRows(self) -> int:
        """Cantidad de filas de la grilla."""
        return self.numRows

    def getNumCols(self) -> int:
        """Cantidad de columnas de la grilla."""
        return self.numCols

    def getSum(self) -> float:
        """Suma de todas las creencias (sirve para revisar la normalización)."""
        return sum(sum(fila) for fila in self.grid)

    def celda_mas_probable(self) -> Tuple[int, int]:
        """Celda ``(fila, columna)`` con la mayor creencia (estimación MAP)."""
        mejor = (0, 0)
        for r in range(self.numRows):
            for c in range(self.numCols):
                if self.grid[r][c] > self.grid[mejor[0]][mejor[1]]:
                    mejor = (r, c)
        return mejor


# --------------------------------------------------------------------------
# Mapas y modelo de transición
# --------------------------------------------------------------------------


class Mapa:
    """Un sector urbano discretizado en celdas.

    Cada celda es un carácter: ``#`` para una manzana de edificios (celda
    intransitable), ``.`` para calle sin sentido preferente y ``^ v < >`` para
    calle con sentido preferente de circulación.
    """

    def __init__(self, nombre: str, celdas: List[str],
                 descripcion: str = "") -> None:
        self.nombre = nombre
        self.celdas = celdas
        self.descripcion = descripcion
        self.filas = len(celdas)
        self.columnas = len(celdas[0]) if celdas else 0
        for fila in celdas:
            if len(fila) != self.columnas:
                raise ValueError(f"mapa {nombre}: filas de distinto largo")

    def es_libre(self, fila: int, columna: int) -> bool:
        """¿La celda está dentro del mapa y no tiene edificios?"""
        if not (0 <= fila < self.filas and 0 <= columna < self.columnas):
            return False
        return self.celdas[fila][columna] != BLOQUEADA

    def sentido(self, fila: int, columna: int) -> Optional[Tuple[int, int]]:
        """Desplazamiento preferente de la celda, o ``None`` si no tiene."""
        return SENTIDOS.get(self.celdas[fila][columna])

    def celdas_libres(self) -> List[Tuple[int, int]]:
        """Lista ordenada de las celdas transitables."""
        return [(f, c) for f in range(self.filas) for c in range(self.columnas)
                if self.es_libre(f, c)]


def cargar_mapa(nombre: str) -> Mapa:
    """Lee ``datos/mapa-<nombre>.json`` y devuelve el :class:`Mapa`."""
    ruta = RUTA_DATOS / f"mapa-{nombre}.json"
    with open(ruta, encoding="utf-8") as archivo:
        crudo = json.load(archivo)
    return Mapa(crudo["nombre"], crudo["celdas"], crudo.get("descripcion", ""))


def modelo_de_transicion(mapa: Mapa) -> Dict[Tuple[Tuple[int, int],
                                                   Tuple[int, int]], float]:
    """Construye ``p(celda_nueva | celda_vieja)`` a partir del mapa.

    El vehículo seguido se mueve una celda por paso de tiempo (o se queda
    donde está). Desde una celda libre reparte peso así:

    * ``PESO_QUEDARSE`` a quedarse en la misma celda;
    * ``PESO_SENTIDO_PREFERENTE`` a avanzar en el sentido de la calle;
    * ``PESO_OTRO_VECINO`` a cada uno de los demás vecinos libres.

    Después normaliza los pesos de cada celda de origen, de modo que
    ``sum(p(nueva | vieja) for nueva) == 1`` para toda celda libre.

    :return: diccionario ``{(celda_vieja, celda_nueva): probabilidad}``. Los
             pares ausentes tienen probabilidad cero.
    """
    trans: Dict[Tuple[Tuple[int, int], Tuple[int, int]], float] = {}
    for fila, columna in mapa.celdas_libres():
        origen = (fila, columna)
        preferente = mapa.sentido(fila, columna)
        pesos: Dict[Tuple[int, int], float] = {origen: float(PESO_QUEDARSE)}
        for dfila, dcolumna in SENTIDOS.values():
            vecino = (fila + dfila, columna + dcolumna)
            if not mapa.es_libre(*vecino):
                continue
            if preferente is not None and (dfila, dcolumna) == preferente:
                pesos[vecino] = float(PESO_SENTIDO_PREFERENTE)
            else:
                pesos[vecino] = float(PESO_OTRO_VECINO)
        total = sum(pesos.values())
        for destino, peso in pesos.items():
            trans[(origen, destino)] = peso / total
    return trans


# --------------------------------------------------------------------------
# Secuencias de mediciones
# --------------------------------------------------------------------------


class Secuencia:
    """Un recorrido grabado: dónde estaba nuestro vehículo y qué midió el sensor.

    Cada paso trae:

    * ``agente``: posición ``(x, y)`` de nuestro vehículo en ese instante;
    * ``observacion``: distancia medida al otro vehículo, con ruido;
    * ``verdad``: celda ``(fila, columna)`` en que realmente estaba el otro
      vehículo. Solo se usa para medir el error: tu filtro no puede mirarla.
    """

    def __init__(self, mapa: str, pasos: List[dict], descripcion: str = "") -> None:
        self.mapa = mapa
        self.pasos = pasos
        self.descripcion = descripcion

    def __len__(self) -> int:
        return len(self.pasos)

    def agente(self, t: int) -> Tuple[float, float]:
        """Posición ``(x, y)`` de nuestro vehículo en el paso ``t``."""
        x, y = self.pasos[t]["agente"]
        return float(x), float(y)

    def observacion(self, t: int) -> float:
        """Distancia medida en el paso ``t``."""
        return float(self.pasos[t]["observacion"])

    def verdad(self, t: int) -> Tuple[int, int]:
        """Celda real del otro vehículo en el paso ``t``."""
        fila, columna = self.pasos[t]["verdad"]
        return int(fila), int(columna)


def cargar_secuencia(nombre: str) -> Secuencia:
    """Lee ``datos/secuencia-<nombre>.json``."""
    ruta = RUTA_DATOS / f"secuencia-{nombre}.json"
    with open(ruta, encoding="utf-8") as archivo:
        crudo = json.load(archivo)
    return Secuencia(crudo["mapa"], crudo["pasos"], crudo.get("descripcion", ""))


# --------------------------------------------------------------------------
# Visualización en texto
# --------------------------------------------------------------------------

#: Escala de grises en ASCII, de menos a más probable.
ESCALA = " .:-=+*%@"


def dibujar_creencia(belief: Belief, mapa: Optional[Mapa] = None,
                     verdad: Optional[Tuple[int, int]] = None,
                     agente: Optional[Tuple[float, float]] = None) -> str:
    """Devuelve la grilla de creencias como texto imprimible.

    Cada celda se dibuja con un carácter de :data:`ESCALA` proporcional a su
    creencia relativa al máximo de la grilla. Las manzanas de edificios salen
    como ``#``; la celda real del otro vehículo, si se entrega, se marca con
    ``X``; la celda de nuestro vehículo, con ``A``.
    """
    maximo = max(max(fila) for fila in belief.grid)
    celda_agente = None
    if agente is not None:
        celda_agente = (yToRow(agente[1]), xToCol(agente[0]))

    lineas = ["    " + "".join(str(c % 10) for c in range(belief.getNumCols()))]
    for fila in range(belief.getNumRows()):
        pintadas = []
        for columna in range(belief.getNumCols()):
            if (fila, columna) == celda_agente:
                pintadas.append("A")
            elif verdad is not None and (fila, columna) == verdad:
                pintadas.append("X")
            elif mapa is not None and not mapa.es_libre(fila, columna):
                pintadas.append("#")
            elif maximo <= 0.0:
                pintadas.append(" ")
            else:
                nivel = belief.getProb(fila, columna) / maximo
                indice = min(len(ESCALA) - 1, int(nivel * len(ESCALA)))
                pintadas.append(ESCALA[indice])
        lineas.append(f"{fila:3d} " + "".join(pintadas))
    lineas.append("    leyenda: '" + ESCALA + "' de menos a más probable; "
                  "# edificio, X vehículo seguido, A nuestro vehículo")
    return "\n".join(lineas)
