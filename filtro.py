#!/usr/bin/env python3
"""Corre el filtro completo sobre una secuencia grabada y reporta el error.

Uso, desde la carpeta de la tarea::

    python filtro.py                     # secuencia "centro", 29 instantes
    python filtro.py --resumen           # sin dibujos, solo los números
    python filtro.py --pasos 6           # dibuja solo los primeros 6 instantes

Para depurar por separado las dos mitades del filtro::

    python filtro.py --solo-observacion  # nunca llama a elapseTime()
    python filtro.py --solo-transicion   # nunca llama a observe()

No abre ninguna ventana: la creencia se dibuja en texto en el terminal. Solo
usa la biblioteca estándar de Python 3.
"""

from __future__ import annotations

import argparse
import sys

# Nada de .pyc en la carpeta de una entrega: el bytecode de submission
# es la solución de referencia en forma decompilable.
sys.dont_write_bytecode = True
from typing import List, Optional, Tuple

import util

try:
    import submission
except Exception as error:  # pragma: no cover - solo para un mensaje amable
    print(f"No se pudo importar submission.py: {error}")
    sys.exit(1)


def promedio(valores: List[float]) -> float:
    """Media aritmética de una lista no vacía."""
    return sum(valores) / len(valores)


def estimar(creencia: util.Belief) -> Optional[Tuple[float, float]]:
    """Posición esperada, o ``None`` si ``posicion_estimada`` aún no está escrita.

    Así se puede correr el filtro para depurar los problemas 2 y 3 antes de
    haber programado el problema 4.
    """
    try:
        return submission.posicion_estimada(creencia)
    except NotImplementedError:
        return None


def correr(nombre_secuencia: str, con_observacion: bool = True,
           con_transicion: bool = True, dibujar: int = 0) -> dict:
    """Ejecuta el filtro y devuelve las métricas de error.

    :param nombre_secuencia: nombre del archivo ``datos/secuencia-<nombre>.json``.
    :param con_observacion: si es False, nunca se llama a ``observe``.
    :param con_transicion: si es False, nunca se llama a ``elapseTime``.
    :param dibujar: cuántos instantes dibujar en el terminal (0 = ninguno).
    :return: diccionario con los errores medios y el acierto de la celda MAP.
             ``error_esperanza`` vale ``None`` mientras ``posicion_estimada``
             no esté implementada.
    """
    secuencia = util.cargar_secuencia(nombre_secuencia)
    mapa = util.cargar_mapa(secuencia.mapa)
    inferencia = submission.ExactInference(mapa)

    errores_esperanza: List[float] = []
    errores_map: List[float] = []
    errores_uniforme: List[float] = []
    aciertos = 0

    esperanza_uniforme = estimar(util.Belief(mapa.filas, mapa.columnas))

    for t in range(len(secuencia)):
        if t > 0 and con_transicion:
            inferencia.elapseTime()
        agente_x, agente_y = secuencia.agente(t)
        if con_observacion:
            inferencia.observe(agente_x, agente_y, secuencia.observacion(t))

        creencia = inferencia.getBelief()
        fila_real, columna_real = secuencia.verdad(t)
        x_real = util.colToX(columna_real)
        y_real = util.rowToY(fila_real)

        estimacion = estimar(creencia)
        if estimacion is not None:
            errores_esperanza.append(
                util.distancia(estimacion[0], estimacion[1], x_real, y_real))
        if esperanza_uniforme is not None:
            errores_uniforme.append(
                util.distancia(esperanza_uniforme[0], esperanza_uniforme[1],
                               x_real, y_real))

        celda_map = creencia.celda_mas_probable()
        errores_map.append(util.distancia(
            util.colToX(celda_map[1]), util.rowToY(celda_map[0]),
            x_real, y_real))
        aciertos += int(celda_map == (fila_real, columna_real))

        if t < dibujar:
            print(f"\n--- instante t = {t + 1} "
                  f"(medición {secuencia.observacion(t):.1f}) ---")
            print(util.dibujar_creencia(creencia, mapa,
                                        verdad=(fila_real, columna_real),
                                        agente=(agente_x, agente_y)))
            if estimacion is None:
                print("    posición esperada: (posicion_estimada sin implementar)"
                      f"   real: ({x_real:.1f}, {y_real:.1f})")
            else:
                print(f"    posición esperada: "
                      f"({estimacion[0]:.1f}, {estimacion[1]:.1f})   "
                      f"real: ({x_real:.1f}, {y_real:.1f})   "
                      f"error: {errores_esperanza[-1]:.1f}")

    return {
        "instantes": len(secuencia),
        "error_esperanza": promedio(errores_esperanza) if errores_esperanza else None,
        "error_map": promedio(errores_map),
        "error_uniforme": promedio(errores_uniforme) if errores_uniforme else None,
        "acierto_map": aciertos / len(secuencia),
        "errores_esperanza": errores_esperanza,
    }


def main() -> int:
    analizador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analizador.add_argument("--secuencia", default="centro",
                            help="nombre de la secuencia grabada en datos/")
    analizador.add_argument("--pasos", type=int, default=4,
                            help="cuántos instantes dibujar (0 = ninguno)")
    analizador.add_argument("--resumen", action="store_true",
                            help="no dibujar nada, solo el resumen final")
    analizador.add_argument("--solo-observacion", action="store_true",
                            help="correr sin la propagación temporal")
    analizador.add_argument("--solo-transicion", action="store_true",
                            help="correr sin la actualización por observación")
    args = analizador.parse_args()

    dibujar = 0 if args.resumen else args.pasos
    try:
        metricas = correr(args.secuencia,
                          con_observacion=not args.solo_transicion,
                          con_transicion=not args.solo_observacion,
                          dibujar=dibujar)
    except NotImplementedError:
        print("\nTodavía faltan bloques por completar en submission.py.")
        print("Para probar solo una mitad del filtro:")
        print("  python filtro.py --solo-observacion   (no usa elapseTime)")
        print("  python filtro.py --solo-transicion    (no usa observe)")
        return 1

    def formatear(valor):
        return "     n/d" if valor is None else f"{valor:8.2f}"

    print("\n" + "=" * 68)
    print(f"Secuencia '{args.secuencia}': {metricas['instantes']} instantes")
    if args.solo_observacion:
        print("Modo: solo actualización por observación (sin elapseTime)")
    if args.solo_transicion:
        print("Modo: solo propagación temporal (sin observe)")
    print("-" * 68)
    print("Error medio de la posición esperada : "
          f"{formatear(metricas['error_esperanza'])}")
    print("Error medio de la celda más probable: "
          f"{formatear(metricas['error_map'])}")
    print("Error medio sin filtrar (uniforme)  : "
          f"{formatear(metricas['error_uniforme'])}")
    print(f"Instantes con la celda MAP correcta : "
          f"{metricas['acierto_map'] * 100:7.1f} %")
    print(f"Desviación del sensor (SONAR_STD)   : {util.SONAR_STD:8.2f}")
    if metricas["error_esperanza"] is None:
        print("(posicion_estimada todavía no está implementada: "
              "falta el problema 4)")
    print("=" * 68)
    return 0


if __name__ == "__main__":
    sys.exit(main())
