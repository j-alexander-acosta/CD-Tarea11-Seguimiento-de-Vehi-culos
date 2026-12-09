#!/usr/bin/env python3
"""Corrector automático de la tarea de Seguimiento de Vehículos.

Uso, desde la carpeta de la tarea:

    python grader.py

Corre completamente sin conexión: no descarga nada ni usa servicios externos.
Solo necesita la biblioteca estándar de Python 3.

Estas son las pruebas visibles: las que puedes ejecutar mientras trabajas.
Suman 60 de los 100 puntos de la tarea y revisan el código de
``submission.py``, con al menos un caso de cada función que tienes que
implementar. Los 40 restantes los pone el corrector del curso, que revisa la
sección de respuestas del comienzo de ``submission.py`` y vuelve a probar las
mismas funciones con otros datos, otro mapa y una secuencia grabada que no
viene en tu copia. Esas partes aparecen acá listadas como "pendiente", con su
puntaje, para que el total cuadre con el que declara el enunciado.

Los tests están organizados para que puedas depurar por separado las dos
mitades del filtro: las partes 2-* tocan únicamente ``observe`` y las partes
3-* únicamente ``elapseTime``. Si una de las dos falla, la otra debería seguir
en verde.

Toda la tarea se corrige de forma automática. Llegar al total completo de las
pruebas visibles es condición necesaria y no suficiente: escribe código que
resuelva el problema, no que calce con estos casos.
"""

from __future__ import annotations

import sys

# No dejar archivos .pyc ni carpetas __pycache__ en la carpeta de la tarea.
sys.dont_write_bytecode = True

import collections  # noqa: E402
import io  # noqa: E402
import signal  # noqa: E402
import traceback  # noqa: E402
from contextlib import redirect_stdout  # noqa: E402
from typing import Callable, Dict, List, Optional  # noqa: E402

import util  # noqa: E402


############################################################
# Motor mínimo de corrección
############################################################


class FalloDeTest(Exception):
    """Se lanza cuando una comprobación del corrector no se cumple."""


class TiempoAgotado(Exception):
    """Se lanza cuando un test excede su límite de tiempo."""


class Parte:
    def __init__(self, nombre: str, descripcion: str, puntos: int,
                 funcion: Optional[Callable], max_segundos: int,
                 clave: str = "") -> None:
        self.clave = clave
        self.nombre = nombre
        self.descripcion = descripcion
        self.puntos = puntos
        self.funcion = funcion
        self.max_segundos = max_segundos
        self.obtenidos = 0
        self.mensajes: List[str] = []


class Corrector:
    """Ejecuta las partes y reporta el puntaje por problema."""

    def __init__(self) -> None:
        self.partes: List[Parte] = []

    def agregar(self, nombre: str, funcion: Callable, puntos: int,
                descripcion: str, max_segundos: int = 10) -> None:
        """Agrega una parte automática que se ejecuta ahora."""
        self.partes.append(Parte(nombre, descripcion, puntos, funcion,
                                 max_segundos))

    def agregar_reservada(self, nombre: str, clave: str, puntos: int,
                          descripcion: str, max_segundos: int = 10) -> None:
        """Agrega una parte automática que solo trae el corrector del curso.

        En esta copia la parte queda pendiente: se lista con su puntaje para que
        el total cuadre con el enunciado, pero no se ejecuta ni suma acá.
        """
        bruta = PRUEBAS_RESERVADAS.get(clave)
        funcion = (lambda f=bruta: f(CONTEXTO)) if bruta is not None else None
        self.partes.append(Parte(nombre, descripcion, puntos, funcion,
                                 max_segundos, clave))

    # --- comprobaciones disponibles dentro de los tests ---

    def require_igual(self, esperado, obtenido, contexto: str = "") -> None:
        """Falla si ``obtenido`` no es igual a ``esperado``."""
        if esperado != obtenido:
            sufijo = f" ({contexto})" if contexto else ""
            raise FalloDeTest(
                f"se esperaba {esperado!r} y se obtuvo {obtenido!r}{sufijo}")

    def require_cercano(self, esperado: float, obtenido: float,
                        contexto: str = "", tolerancia: float = 1e-9) -> None:
        """Falla si los dos números difieren en más que ``tolerancia`` relativa."""
        try:
            diferencia = abs(float(obtenido) - float(esperado))
        except (TypeError, ValueError):
            raise FalloDeTest(
                f"se esperaba un número cercano a {esperado!r} y se obtuvo "
                f"{obtenido!r}" + (f" ({contexto})" if contexto else ""))
        if diferencia > tolerancia * max(1.0, abs(float(esperado))):
            sufijo = f" ({contexto})" if contexto else ""
            raise FalloDeTest(
                f"se esperaba {esperado!r} y se obtuvo {obtenido!r}, "
                f"difieren en {diferencia:.3g}{sufijo}")

    def require_verdadero(self, condicion, contexto: str = "") -> None:
        """Falla si ``condicion`` no es verdadera."""
        if not condicion:
            sufijo = f" ({contexto})" if contexto else ""
            raise FalloDeTest(f"la condición no se cumple{sufijo}")

    # --- ejecución ---

    def _correr_parte(self, parte: Parte) -> None:
        salida = io.StringIO()
        usa_alarma = hasattr(signal, "SIGALRM")
        anterior = None
        if usa_alarma:
            def manejador(signum, frame):
                raise TiempoAgotado(
                    f"el test superó los {parte.max_segundos} segundos")
            anterior = signal.signal(signal.SIGALRM, manejador)
            signal.alarm(parte.max_segundos)
        try:
            with redirect_stdout(salida):
                parte.funcion()
            parte.obtenidos = parte.puntos
        except FalloDeTest as e:
            parte.mensajes.append(f"comprobación fallida: {e}")
        except TiempoAgotado as e:
            parte.mensajes.append(str(e))
        except NotImplementedError:
            parte.mensajes.append("todavía sin implementar")
        except Exception:
            ultima = traceback.format_exc(limit=3).strip().splitlines()[-1]
            parte.mensajes.append(f"excepción: {ultima}")
        finally:
            if usa_alarma:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, anterior)

    def correr(self) -> int:
        por_problema: Dict[str, List[Parte]] = collections.OrderedDict()
        for parte in self.partes:
            por_problema.setdefault(parte.nombre[0], []).append(parte)

        print("=" * 72)
        print("Corrector de la tarea: Seguimiento de Vehículos")
        print("=" * 72)

        obtenido = posible = pendiente = 0

        for problema, partes in por_problema.items():
            print(f"\nProblema {problema}")
            for parte in partes:
                if parte.funcion is None:
                    pendiente += parte.puntos
                    print(f"  [{parte.nombre}] ----  0/{parte.puntos} "
                          f"(pendiente) — {parte.descripcion}")
                    continue
                self._correr_parte(parte)
                obtenido += parte.obtenidos
                posible += parte.puntos
                estado = "OK  " if parte.obtenidos == parte.puntos else "FALLA"
                print(f"  [{parte.nombre}] {estado}  {parte.obtenidos}/"
                      f"{parte.puntos} — {parte.descripcion}")
                for mensaje in parte.mensajes:
                    print(f"        {mensaje}")

        total = posible + pendiente
        print("\n" + "-" * 72)
        print(f"Puntaje obtenido acá        : {obtenido}/{posible}")
        if pendiente:
            print(f"Puntos que pone la corrección: {pendiente} "
                  "(la sección de respuestas y las pruebas con otros datos)")
        print(f"Puntaje total de la tarea    : {total}")
        print("-" * 72)
        if pendiente:
            print("Toda la tarea se corrige de forma automática. Esta copia solo")
            print("trae las pruebas visibles, que revisan tu código; el resto lo")
            print("pone el corrector del curso, que además lee la sección de")
            print("respuestas del comienzo de submission.py.")
            print("-" * 72)
        return 0 if posible and obtenido == posible else 1


############################################################
# Carga de la entrega
############################################################

try:
    import submission
except Exception:
    print("No se pudo importar submission.py:")
    traceback.print_exc()
    sys.exit(1)

corrector = Corrector()

MAPA_PLAZA = util.cargar_mapa("plaza")
MAPA_CENTRO = util.cargar_mapa("centro")


############################################################
# Utilidades compartidas por los tests
############################################################


def creencia_puntual(mapa: util.Mapa, celda) -> util.Belief:
    """Creencia que pone toda la masa en una sola celda."""
    creencia = util.Belief(mapa.filas, mapa.columnas, 0.0)
    creencia.setProb(celda[0], celda[1], 1.0)
    return creencia


def distribucion_estacionaria(mapa: util.Mapa) -> Dict:
    """Distribución estacionaria del modelo de transición del mapa.

    El modelo de transición de un mapa sin sentidos preferentes es una
    caminata aleatoria reversible con pesos simétricos, así que su
    distribución estacionaria es proporcional al peso total que sale de cada
    celda: ``PESO_QUEDARSE`` más un ``PESO_OTRO_VECINO`` por vecino libre.
    """
    pesos = {}
    for fila, columna in mapa.celdas_libres():
        vecinos = sum(1 for dfila, dcolumna in util.SENTIDOS.values()
                      if mapa.es_libre(fila + dfila, columna + dcolumna))
        pesos[(fila, columna)] = (util.PESO_QUEDARSE
                                  + util.PESO_OTRO_VECINO * vecinos)
    total = sum(pesos.values())
    return {celda: peso / total for celda, peso in pesos.items()}


def creencia_de_lista(filas: List[List[float]]) -> util.Belief:
    """Arma una :class:`util.Belief` a partir de una lista de listas."""
    creencia = util.Belief(len(filas), len(filas[0]), 0.0)
    for f, fila in enumerate(filas):
        for c, valor in enumerate(fila):
            creencia.setProb(f, c, valor)
    return creencia


class Contexto:
    """Lo que las pruebas reservadas necesitan del corrector."""

    require_igual = staticmethod(corrector.require_igual)
    require_cercano = staticmethod(corrector.require_cercano)
    require_verdadero = staticmethod(corrector.require_verdadero)
    fallo = FalloDeTest
    creencia_puntual = staticmethod(creencia_puntual)
    distribucion_estacionaria = staticmethod(distribucion_estacionaria)
    mapa_plaza = MAPA_PLAZA
    mapa_centro = MAPA_CENTRO
    submission = submission
    util = util


CONTEXTO = Contexto()

# Las pruebas con otros datos y la revisión de la sección de respuestas las
# instala el corrector del curso. Acá las partes quedan listadas con su puntaje,
# para que el total cuadre con el enunciado, pero sin función que ejecutar.
PRUEBAS_RESERVADAS: Dict[str, Callable] = {}


############################################################
# Problema 1: el modelo en papel (sección de respuestas)
############################################################

corrector.agregar_reservada(
    "1a", "p1_red", 4,
    "la red bayesiana: a_t y las independencias condicionales")
corrector.agregar_reservada(
    "1b", "p1_conjunta", 4,
    "cuántos números guarda la tabla y cuántos la factorización")
corrector.agregar_reservada(
    "1c", "p1_observacion", 4,
    "actualización por observación en el modelo de juguete")
corrector.agregar_reservada(
    "1d", "p1_transicion", 4,
    "propagación temporal en el modelo de juguete")


############################################################
# Problema 2: actualización por observación
############################################################


def test_2_1():
    """Dos observaciones seguidas sobre la plaza, con valores exactos."""
    inferencia = submission.ExactInference(MAPA_PLAZA)
    inferencia.observe(15.0, 15.0, 100.0)
    creencia = inferencia.getBelief()
    corrector.require_cercano(1.0, creencia.getSum(),
                              "la creencia debe sumar 1")
    esperado_uno = {(0, 3): 0.08469790151796615,
                    (2, 2): 0.07204524046470016,
                    (3, 1): 0.09286745645176755,
                    (4, 0): 0.05821195964939174}
    for (fila, columna), valor in sorted(esperado_uno.items()):
        corrector.require_cercano(
            valor, creencia.getProb(fila, columna),
            f"celda ({fila}, {columna}) tras la primera medición")

    inferencia.observe(165.0, 165.0, 120.0)
    creencia = inferencia.getBelief()
    corrector.require_cercano(1.0, creencia.getSum(),
                              "la creencia debe sumar 1")
    esperado_dos = {(0, 3): 0.017542714423051928,
                    (2, 2): 0.12091950624583898,
                    (3, 1): 0.12960113131718953,
                    (4, 0): 0.026824914179950702}
    for (fila, columna), valor in sorted(esperado_dos.items()):
        corrector.require_cercano(
            valor, creencia.getProb(fila, columna),
            f"celda ({fila}, {columna}) tras la segunda medición")


corrector.agregar("2-1", test_2_1, 14,
                  "observe: dos mediciones sobre la plaza, valores exactos")


#: Razones esperadas entre la creencia de una celda y la de la celda (0, 0)
#: después de la única medición del test 2-2, sobre el mapa ``plaza``. Van
#: tabuladas como constantes a propósito: la creencia previa es uniforme, así
#: que estas razones coinciden con las de las verosimilitudes, y recalcularlas
#: acá obligaría a escribir en este archivo la misma fórmula que el problema 2
#: te pide deducir. Se obtuvieron ejecutando la implementación de referencia.
RAZONES_2_2 = {
    (0, 1): 1.0554502391847909,
    (0, 3): 0.6380145826700363,
    (0, 5): 0.00868608849131851,
    (1, 1): 0.3981077597869082,
    (1, 3): 1.0476886648240014,
    (2, 0): 0.07908571256837703,
    (2, 4): 1.0,
    (3, 1): 6.631910402457196e-05,
    (3, 5): 0.29492548224492204,
    (4, 0): 0.07908571256837703,
    (5, 2): 0.6138627527082093,
    (5, 4): 0.6380145826700363,
}


def test_2_2():
    """Con creencia previa uniforme, la razón entre dos celdas es la de las
    verosimilitudes: aísla la multiplicación de la normalización."""
    inferencia = submission.ExactInference(MAPA_PLAZA)
    inferencia.observe(45.0, 105.0, 88.0)
    creencia = inferencia.getBelief()

    corrector.require_cercano(1.0, creencia.getSum(),
                              "la creencia debe sumar 1")
    for fila in range(creencia.getNumRows()):
        for columna in range(creencia.getNumCols()):
            corrector.require_verdadero(
                creencia.getProb(fila, columna) > 0.0,
                f"con una sola medición ninguna celda queda en cero: "
                f"({fila}, {columna})")

    for (fila, columna), razon in sorted(RAZONES_2_2.items()):
        corrector.require_cercano(
            razon,
            creencia.getProb(fila, columna) / creencia.getProb(0, 0),
            f"razón de creencias entre ({fila}, {columna}) y (0, 0)",
            tolerancia=1e-8)


corrector.agregar("2-2", test_2_2, 6,
                  "observe: la creencia queda proporcional a la verosimilitud")

corrector.agregar_reservada("2-3", "observacion_otros", 4,
                            "observe con otros datos y otro mapa")


############################################################
# Problema 3: propagación temporal
############################################################


def test_3_1():
    """Desde una creencia puntual, un paso reproduce el modelo de transición."""
    inferencia = submission.ExactInference(MAPA_PLAZA)
    inferencia.belief = creencia_puntual(MAPA_PLAZA, (0, 0))
    inferencia.elapseTime()
    creencia = inferencia.getBelief()

    corrector.require_cercano(1.0, creencia.getSum(),
                              "la creencia debe sumar 1")
    corrector.require_cercano(0.50, creencia.getProb(0, 0),
                              "quedarse en la celda de partida")
    corrector.require_cercano(0.25, creencia.getProb(0, 1),
                              "avanzar al este")
    corrector.require_cercano(0.25, creencia.getProb(1, 0),
                              "avanzar al sur")
    corrector.require_cercano(0.0, creencia.getProb(1, 1),
                              "en un paso no se llega en diagonal")
    corrector.require_cercano(0.0, creencia.getProb(3, 4),
                              "en un paso no se llega al otro extremo")


corrector.agregar("3-1", test_3_1, 10,
                  "elapseTime: un paso desde una creencia puntual")


def test_3_2():
    """Tras muchos pasos la creencia converge a la distribución estacionaria."""
    inferencia = submission.ExactInference(MAPA_PLAZA)
    for _ in range(300):
        inferencia.elapseTime()
    creencia = inferencia.getBelief()
    estacionaria = distribucion_estacionaria(MAPA_PLAZA)

    corrector.require_cercano(1.0, creencia.getSum(),
                              "la creencia debe sumar 1")
    for fila in range(creencia.getNumRows()):
        for columna in range(creencia.getNumCols()):
            esperado = estacionaria.get((fila, columna), 0.0)
            corrector.require_cercano(
                esperado, creencia.getProb(fila, columna),
                f"celda ({fila}, {columna}) en la distribución estacionaria",
                tolerancia=1e-6)


corrector.agregar("3-2", test_3_2, 10,
                  "elapseTime: converge a la distribución estacionaria")

corrector.agregar_reservada(
    "3-3", "transicion_otros", 4,
    "elapseTime sobre el mapa centro, con sentidos de calle")


############################################################
# Problema 4: el filtro completo
############################################################


def test_4_1():
    """posicion_estimada es la esperanza de la posición bajo la creencia."""
    uniforme = util.Belief(6, 6)
    x, y = submission.posicion_estimada(uniforme)
    corrector.require_cercano(90.0, x, "x esperado de una creencia uniforme")
    corrector.require_cercano(90.0, y, "y esperado de una creencia uniforme")

    dos_puntos = creencia_de_lista([[0.5, 0.0], [0.0, 0.5]])
    x, y = submission.posicion_estimada(dos_puntos)
    corrector.require_cercano(30.0, x, "x esperado de media entre (0,0) y (1,1)")
    corrector.require_cercano(30.0, y, "y esperado de media entre (0,0) y (1,1)")

    sesgada = creencia_de_lista([[0.25, 0.75], [0.0, 0.0]])
    x, y = submission.posicion_estimada(sesgada)
    corrector.require_cercano(37.5, x, "x esperado con pesos 0,25 y 0,75")
    corrector.require_cercano(15.0, y, "y esperado con pesos 0,25 y 0,75")


corrector.agregar("4-1", test_4_1, 10,
                  "posicion_estimada: esperanza de la posición")


def test_4_2():
    """El filtro entero sobre la secuencia grabada que viene en ``datos/``.

    Repite el bucle de ``filtro.py`` sobre los primeros ocho instantes de
    ``datos/secuencia-centro.json``: propagar, incorporar la medición y
    resumir la creencia en un punto. Exige que ``observe``, ``elapseTime`` y
    ``posicion_estimada`` funcionen juntas y en ese orden, que es lo que
    ninguna de las tres pruebas anteriores alcanza a comprobar por separado.
    """
    secuencia = util.cargar_secuencia("centro")
    mapa = util.cargar_mapa(secuencia.mapa)
    inferencia = submission.ExactInference(mapa)

    for t in range(8):
        if t > 0:
            inferencia.elapseTime()
        agente_x, agente_y = secuencia.agente(t)
        inferencia.observe(agente_x, agente_y, secuencia.observacion(t))
        creencia = inferencia.getBelief()

        corrector.require_cercano(
            1.0, creencia.getSum(),
            f"la creencia debe sumar 1 en el instante {t + 1}")
        if t > 0:
            # Desde la primera propagación ya no queda masa en las manzanas.
            for fila in range(mapa.filas):
                for columna in range(mapa.columnas):
                    if not mapa.es_libre(fila, columna):
                        corrector.require_cercano(
                            0.0, creencia.getProb(fila, columna),
                            f"la celda ({fila}, {columna}) tiene edificios y "
                            f"conserva creencia en el instante {t + 1}")
        if t == 3:
            corrector.require_igual(
                (10, 4), creencia.celda_mas_probable(),
                "celda más probable en el instante 4")
            x, y = submission.posicion_estimada(creencia)
            corrector.require_cercano(121.49648956053574, x,
                                      "x esperado en el instante 4",
                                      tolerancia=1e-8)
            corrector.require_cercano(312.81733061982345, y,
                                      "y esperado en el instante 4",
                                      tolerancia=1e-8)

    creencia = inferencia.getBelief()
    corrector.require_igual((10, 7), creencia.celda_mas_probable(),
                            "celda más probable en el instante 8")
    x, y = submission.posicion_estimada(creencia)
    corrector.require_cercano(199.70704597274, x,
                              "x esperado en el instante 8", tolerancia=1e-8)
    corrector.require_cercano(310.63052012026634, y,
                              "y esperado en el instante 8", tolerancia=1e-8)

    fila, columna = secuencia.verdad(7)
    corrector.require_verdadero(
        util.distancia(x, y, util.colToX(columna), util.rowToY(fila))
        < 2 * util.SONAR_STD,
        "tras ocho instantes la posición esperada debe estar a menos de dos "
        "desviaciones del sensor de la posición real")


corrector.agregar("4-2", test_4_2, 10,
                  "el filtro completo sobre la secuencia grabada de datos/")

corrector.agregar_reservada(
    "4-3", "filtro_completo", 4,
    "el filtro completo sobre una secuencia grabada reservada")

corrector.agregar_reservada(
    "4-4", "p4_cifras", 2,
    "las cuatro cifras del resumen del filtro")
corrector.agregar_reservada(
    "4-5", "p4_sigma", 1,
    "el error del filtro frente a la desviación del sensor")
corrector.agregar_reservada(
    "4-6", "p4_mitades", 1,
    "las dos mitades del filtro corridas por separado")


############################################################
# Problema 5: varios vehículos indistinguibles (respuestas)
############################################################

corrector.agregar_reservada(
    "5-1", "p5_verosimilitud", 2,
    "la verosimilitud de dos mediciones sin etiqueta")
corrector.agregar_reservada(
    "5-2", "p5_factoriza", 2,
    "la posterior conjunta de dos vehículos no se factoriza")
corrector.agregar_reservada(
    "5-3", "p5_maximizadores", 2,
    "cuántas asignaciones maximizan la posterior")
corrector.agregar_reservada(
    "5-4", "p5_costo", 2,
    "cuántos estados y cuántos términos cuesta la inferencia")


if __name__ == "__main__":
    sys.exit(corrector.correr())
