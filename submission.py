"""Filtro exacto para un modelo oculto de Markov: seguimiento de un vehículo.

Este es el ÚNICO archivo que debes editar y el único que se entrega. Trae dos
cosas: la sección de respuestas del comienzo, con las constantes de los
problemas 1, 4 y 5, y el código, con tres bloques por completar, marcados con
``# BEGIN_TU_CODIGO`` / ``# END_TU_CODIGO``:

1. :meth:`ExactInference.observe`   — actualización por observación.
2. :meth:`ExactInference.elapseTime` — propagación temporal.
3. :func:`posicion_estimada`         — posición esperada bajo la creencia.

Los tres son cortos (menos de diez líneas cada uno). Lo difícil no es escribir
el código, sino tener clara la fórmula que estás implementando: resuelve
primero el problema 1 del enunciado y después programa.

No cambies los nombres de las clases, las firmas de las funciones ni los
nombres de las constantes: el corrector los busca tal cual.

Solo se permite la biblioteca estándar de Python 3.
"""

from __future__ import annotations

from typing import Dict, Tuple

import util
from util import Belief, Mapa


##########################################################################
##########################################################################
##
##  SECCIÓN DE RESPUESTAS
##
##  Acá va lo que no es código: las respuestas de los problemas 1, 4 y 5.
##  El corrector del curso lee estas constantes tal cual, así que no
##  cambies sus nombres ni escribas texto adentro de los valores.
##
##  Los números se pueden escribir como enteros o como decimales: 3, 3.0
##  y 3.00 son la misma respuesta. Cada constante dice con cuántos
##  decimales se compara; escribe al menos esa cantidad. Las letras de las
##  alternativas se pueden escribir en minúscula o en mayúscula.
##
##  Más abajo, después de esta sección, empieza el código.
##
##########################################################################
##########################################################################


############################################################
# 1a. La red bayesiana del modelo
#
# Alternativas de P1_ROL_DE_A (por qué a_t, la posición de nuestro propio
# vehículo, no es un nodo aleatorio de la red):
#
#   "a"  porque su valor cambia en cada instante, y una red bayesiana solo
#        admite variables que no cambian con el tiempo
#   "b"  porque la conocemos con certeza en todo instante: entra en la
#        densidad de emisión como un parámetro conocido, igual que sigma
#   "c"  porque no influye en la medición D_t, que depende solo de C_t
#   "d"  porque es una variable oculta más, que el filtro estima junto con C_t
#
# Alternativas de P1_INDEPENDENCIAS (qué par de igualdades afirma la
# estructura de la red):
#
#   "a"  p(d_t | c_1..c_t, d_1..d_{t-1}) = p(d_t | c_t)   y
#        p(c_{t+1} | c_1..c_t, d_1..d_t) = p(c_{t+1} | c_t)
#   "b"  p(d_t | c_1..c_t, d_1..d_{t-1}) = p(d_t)         y
#        p(c_{t+1} | c_1..c_t, d_1..d_t) = p(c_{t+1})
#   "c"  p(c_t | d_1..d_t) = p(c_t | d_t)                 y
#        p(d_t | c_t) = p(d_t | c_{t-1})
#   "d"  p(d_t | c_1..c_t, d_1..d_{t-1}) = p(d_t | c_1)   y
#        p(c_{t+1} | c_1..c_t, d_1..d_t) = p(c_{t+1} | c_1)
############################################################

# BEGIN_TU_CODIGO
P1_ROL_DE_A = 'b'
# END_TU_CODIGO

# BEGIN_TU_CODIGO
P1_INDEPENDENCIAS = 'a'
# END_TU_CODIGO


############################################################
# 1b. El tamaño de la conjunta
#
# Se comparan como números enteros (0 decimales). Puedes escribirlos como
# potencias: 2 ** 10 es una respuesta válida.
############################################################

# Cuántas entradas tiene una tabla de la conjunta de las posiciones
# p(c_1, ..., c_T) con N = 110 celdas y T = 29 instantes.
# BEGIN_TU_CODIGO
P1_ENTRADAS_CONJUNTA = 110 ** 29
# END_TU_CODIGO

# Cuántos números basta guardar usando la factorización del modelo, con la
# misma N = 110: los de la distribución inicial más los de la de transición,
# usando la cota de a lo más cinco destinos por celda.
# BEGIN_TU_CODIGO
P1_ENTRADAS_FACTORIZADA = 660
# END_TU_CODIGO


############################################################
# 1c. La actualización por observación en el modelo de juguete
#
# Tres celdas, numeradas 1, 2 y 3. Antes de incorporar la medición del
# instante t la creencia es
#
#     Bgorro_t = (0,5   0,3   0,2),
#
# y las verosimilitudes de la medición observada son
#
#     p(d_t | 1) = 0,1     p(d_t | 2) = 0,4     p(d_t | 3) = 0,5.
#
# Ambas respuestas se comparan con tres decimales.
############################################################

# La constante de normalización p(d_t | d_1, ..., d_{t-1}).
# BEGIN_TU_CODIGO
P1_CONSTANTE_NORMALIZACION = 0.27
# END_TU_CODIGO

# La creencia actualizada de la celda 2, o sea B_t(2).
# BEGIN_TU_CODIGO
P1_CREENCIA_ACTUALIZADA = 0.444444
# END_TU_CODIGO


############################################################
# 1d. La propagación temporal en el mismo modelo de juguete
#
# Partiendo de la creencia B_t que acabas de calcular en 1c, y con el modelo
# de transición p(celda nueva | celda vieja)
#
#     p(1|1) = 0,5    p(2|1) = 0,5
#     p(1|2) = 0,25   p(2|2) = 0,5    p(3|2) = 0,25
#                     p(2|3) = 0,5    p(3|3) = 0,5
#
# (los pares que no aparecen tienen probabilidad cero).
#
# Alternativas de P1_SIN_NORMALIZACION (por qué esta propagación no necesita
# ninguna constante de normalización, a diferencia de 1c):
#
#   "a"  porque la suma sobre la celda nueva de p(nueva | vieja) vale 1 para
#        toda celda vieja, así que el resultado ya suma 1
#   "b"  porque las creencias son siempre positivas, y una suma de números
#        positivos nunca hay que normalizarla
#   "c"  porque la constante ya se absorbió al normalizar en el paso de
#        observación, y sirve para los dos pasos
#   "d"  porque el modelo de transición es simétrico: p(nueva | vieja) es
#        igual a p(vieja | nueva)
############################################################

# La creencia propagada de la celda 1, o sea Bgorro_{t+1}(1). Se compara con
# tres decimales.
# BEGIN_TU_CODIGO
P1_CREENCIA_PROPAGADA = 0.203704
# END_TU_CODIGO

# BEGIN_TU_CODIGO
P1_SIN_NORMALIZACION = 'a'
# END_TU_CODIGO


############################################################
# 4b. Las cifras del filtro sobre la secuencia 'centro'
#
# Salen de correr `python filtro.py`, que usa tu propio código. Las cuatro se
# comparan con los mismos decimales con que las imprime el programa: dos
# decimales los tres errores y un decimal el porcentaje.
############################################################

# Error medio de la posición esperada.
# BEGIN_TU_CODIGO
P4_ERROR_ESPERANZA = 26.12
# END_TU_CODIGO

# Error medio de la celda más probable.
# BEGIN_TU_CODIGO
P4_ERROR_MAP = 17.18
# END_TU_CODIGO

# Error medio sin filtrar, o sea con la creencia uniforme.
# BEGIN_TU_CODIGO
P4_ERROR_UNIFORME = 136.13
# END_TU_CODIGO

# Porcentaje de instantes en que la celda más probable era la correcta.
# Escríbelo como porcentaje: 40,5 % se responde con 40.5.
# BEGIN_TU_CODIGO
P4_ACIERTO_MAP = 62.1
# END_TU_CODIGO


############################################################
# 4c. Por qué el filtro estima mejor que una sola medición
#
# El error de la celda más probable es menor que sigma = 20, la desviación
# del sensor.
#
#   "a"  porque el filtro promedia varias mediciones tomadas desde la misma
#        posición, y el promedio de n mediciones tiene desviación
#        sigma / raíz(n)
#   "b"  porque acumula evidencia en el tiempo: nuestro vehículo se mueve, así
#        que las circunferencias de instantes sucesivos se cortan, y el modelo
#        de transición encadena esa evidencia en vez de partir de cero
#   "c"  porque normalizar la creencia en cada paso reduce el error
#   "d"  porque la celda más probable siempre cae en la celda verdadera cuando
#        sigma es menor que el lado de la celda
############################################################

# BEGIN_TU_CODIGO
P4_MEJOR_QUE_SIGMA = 'b'
# END_TU_CODIGO


############################################################
# 4d. Las dos mitades del filtro por separado
#
# Alternativas de P4_SOLO_OBSERVACION (qué le pasa a la creencia cuando se
# apaga la propagación temporal, o sea `python filtro.py --solo-observacion`):
#
#   "a"  se concentra, con mucha confianza, en la zona donde el vehículo
#        estuvo al principio; como en realidad se mueve, esa certeza es
#        errónea y ya no se puede corregir, porque la creencia quedó casi en
#        cero fuera de esa zona
#   "b"  se queda uniforme, porque sin transición las mediciones no la
#        modifican
#   "c"  converge a la distribución estacionaria de la caminata por las calles
#   "d"  reparte masa sobre las manzanas de edificios, y de ahí viene todo el
#        error
#
# Alternativas de P4_SOLO_TRANSICION (qué le pasa cuando se apaga la
# actualización por observación, o sea `python filtro.py --solo-transicion`):
#
#   "a"  el error queda igual que el del filtro completo, porque casi toda la
#        información la aporta el modelo de transición
#   "b"  la creencia converge a la distribución estacionaria de la caminata y
#        no contiene ninguna información sobre este vehículo en particular, así
#        que el error queda al nivel de no filtrar
#   "c"  la creencia se concentra en la celda de partida y se queda ahí
#   "d"  la creencia deja de sumar 1, y por eso el error se dispara
############################################################

# BEGIN_TU_CODIGO
P4_SOLO_OBSERVACION = 'a'
# END_TU_CODIGO

# BEGIN_TU_CODIGO
P4_SOLO_TRANSICION = 'b'
# END_TU_CODIGO


############################################################
# 5a. La posterior conjunta con dos vehículos indistinguibles
#
# Alternativas de P5_FACTORIZA (qué le pasa a la posterior conjunta de K = 2
# vehículos cuando las mediciones llegan sin etiqueta):
#
#   "a"  se factoriza como p(c_11 | e_1) p(c_12 | e_1), porque los dos
#        vehículos se mueven de manera independiente
#   "b"  no se factoriza: la suma sobre los dos emparejamientos posibles
#        acopla las dos posiciones, aunque los vehículos se muevan de manera
#        independiente
#   "c"  se factoriza solo cuando las dos mediciones son iguales
#   "d"  no está definida, porque las distancias verdaderas D_1i no se observan
############################################################

# BEGIN_TU_CODIGO
P5_FACTORIZA = 'b'
# END_TU_CODIGO

# El valor de la verosimilitud p(e_1 | c_11, c_12) en el ejemplo numérico del
# enunciado, donde la densidad gaussiana toma los valores
#
#     p_N(e_11; mu_1) = 0,5     p_N(e_12; mu_1) = 0,2
#     p_N(e_11; mu_2) = 0,1     p_N(e_12; mu_2) = 0,4
#
# con mu_i la distancia entre nuestro vehículo y la celda c_1i. Se compara con
# tres decimales.
# BEGIN_TU_CODIGO
P5_VEROSIMILITUD_DESORDENADA = 0.11
# END_TU_CODIGO


############################################################
# 5b. Cuántos maximizadores y cuánto cuesta la inferencia exacta
#
# Los tres son números enteros.
############################################################

# Con K = 4 vehículos, mediciones sin etiqueta, la misma distribución inicial
# para todos y celdas maximizadoras distintas entre sí: cuántas asignaciones
# alcanzan el máximo de la posterior, al menos.
# BEGIN_TU_CODIGO
P5_MAXIMIZADORES = 24
# END_TU_CODIGO

# Cuántos estados tendría que recorrer una creencia sobre la tupla completa de
# posiciones, con N = 110 celdas y K = 3 vehículos.
# BEGIN_TU_CODIGO
P5_ESTADOS_CONJUNTOS = 110 ** 3
# END_TU_CODIGO

# Cuántos términos tiene la suma de la verosimilitud de una actualización por
# observación con K = 5 vehículos.
# BEGIN_TU_CODIGO
P5_TERMINOS_VEROSIMILITUD = 120
# END_TU_CODIGO


##########################################################################
##########################################################################
##
##  CÓDIGO
##
##  De acá para abajo van los tres bloques de programación.
##
##########################################################################
##########################################################################


class ExactInference:
    """Mantiene la creencia sobre la celda en que está el otro vehículo.

    "Exacta" quiere decir que se guarda la probabilidad de todas las celdas de
    la grilla, sin aproximar. Es correcto pero cuesta ``O(celdas)`` por paso; en
    mapas grandes se usan filtros de partículas, que aproximan la creencia con
    una muestra.
    """

    def __init__(self, mapa: Mapa) -> None:
        """Parte de una creencia uniforme sobre todas las celdas del mapa.

        :param mapa: el sector urbano donde ocurre el seguimiento.
        """
        self.mapa = mapa
        #: Creencia actual, un objeto :class:`util.Belief`.
        self.belief = util.Belief(mapa.filas, mapa.columnas)
        #: ``self.transProb[(celda_vieja, celda_nueva)]`` es
        #: ``p(celda_nueva | celda_vieja)``. Los pares que no están en el
        #: diccionario tienen probabilidad cero y puedes ignorarlos.
        self.transProb: Dict[Tuple[Tuple[int, int], Tuple[int, int]], float] = \
            util.modelo_de_transicion(mapa)

    # ------------------------------------------------------------------
    # Problema 2: actualización por observación
    # ------------------------------------------------------------------
    def observe(self, agentX: float, agentY: float, observedDist: float) -> None:
        """Incorpora una medición del sensor a la creencia, en el mismo objeto.

        Implementa

        .. math::
            \\mathbb P(C_t = c \\mid d_1, \\dots, d_t) \\;\\propto\\;
            \\mathbb P(C_t = c \\mid d_1, \\dots, d_{t-1})\\; p(d_t \\mid c)

        donde :math:`p(d_t \\mid c)` es la densidad de una gaussiana de media
        igual a la distancia real entre nuestro vehículo y el centro de la
        celda ``c``, y desviación estándar :data:`util.SONAR_STD`.

        :param agentX: coordenada ``x`` de NUESTRO vehículo.
        :param agentY: coordenada ``y`` de NUESTRO vehículo.
        :param observedDist: distancia medida al otro vehículo (con ruido).

        Indicaciones:

        * el centro de la celda ``(fila, columna)`` está en
          ``util.colToX(columna)``, ``util.rowToY(fila)``;
        * usa ``util.pdf(media, desviacion, valor)`` respetando ese orden;
        * modifica ``self.belief`` en el lugar, con ``setProb`` o ``getProb``;
        * no olvides normalizar al final: ``self.belief.normalize()``.
        """
        # BEGIN_TU_CODIGO
        for fila in range(self.belief.getNumRows()):
            y = util.rowToY(fila)
            for col in range(self.belief.getNumCols()):
                x = util.colToX(col)
                dist_real = util.distancia(agentX, agentY, x, y)
                verosimilitud = util.pdf(dist_real, util.SONAR_STD, observedDist)
                self.belief.setProb(
                    fila, col, self.belief.getProb(fila, col) * verosimilitud
                )
        self.belief.normalize()
        # END_TU_CODIGO

    # ------------------------------------------------------------------
    # Problema 3: propagación temporal
    # ------------------------------------------------------------------
    def elapseTime(self) -> None:
        """Avanza la creencia un paso de tiempo con el modelo de transición.

        Implementa

        .. math::
            \\mathbb P(C_{t+1} = c' \\mid d_1, \\dots, d_t) \\;=\\;
            \\sum_{c} \\mathbb P(C_t = c \\mid d_1, \\dots, d_t)\\; p(c' \\mid c)

        Indicaciones:

        * recorre ``self.transProb.items()``: cada clave es un par
          ``(celda_vieja, celda_nueva)`` y cada valor, ``p(nueva | vieja)``;
        * construye una creencia NUEVA y vacía (``util.Belief(filas, columnas,
          0.0)``) y acumula en ella con ``addProb``. Si acumulas sobre
          ``self.belief`` mientras la lees, estarás mezclando el instante ``t``
          con el ``t+1`` y el resultado será incorrecto;
        * al terminar, reemplaza ``self.belief`` y normaliza.
        """
        # BEGIN_TU_CODIGO
        nueva = util.Belief(
            self.belief.getNumRows(), self.belief.getNumCols(), 0.0
        )
        for (celda_vieja, celda_nueva), prob_trans in self.transProb.items():
            fila_vieja, col_vieja = celda_vieja
            fila_nueva, col_nueva = celda_nueva
            nueva.addProb(
                fila_nueva,
                col_nueva,
                self.belief.getProb(fila_vieja, col_vieja) * prob_trans,
            )
        self.belief = nueva
        self.belief.normalize()
        # END_TU_CODIGO

    def getBelief(self) -> Belief:
        """Devuelve la creencia actual (debe sumar 1)."""
        return self.belief


# ----------------------------------------------------------------------
# Problema 4: resumen puntual de la creencia
# ----------------------------------------------------------------------
def posicion_estimada(belief: Belief) -> Tuple[float, float]:
    """Posición esperada del vehículo seguido bajo la creencia.

    Es la esperanza de la posición respecto de la distribución ``belief``:

    .. math::
        \\hat x = \\sum_{f, c} \\mathbb P(C = (f,c))\\, \\text{colToX}(c),
        \\qquad
        \\hat y = \\sum_{f, c} \\mathbb P(C = (f,c))\\, \\text{rowToY}(f)

    :param belief: creencia normalizada sobre las celdas.
    :return: la tupla ``(x, y)`` con la posición esperada, en las coordenadas
             del mundo (las mismas de ``colToX`` y ``rowToY``).
    """
    # BEGIN_TU_CODIGO
    x_esp = 0.0
    y_esp = 0.0
    for fila in range(belief.getNumRows()):
        y = util.rowToY(fila)
        for col in range(belief.getNumCols()):
            p = belief.getProb(fila, col)
            x_esp += p * util.colToX(col)
            y_esp += p * y
    return (x_esp, y_esp)
    # END_TU_CODIGO
