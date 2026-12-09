# Tarea: Seguimiento de Vehículos

Ciencia de Datos — Universidad Católica del Norte

Acompaña las sesiones de redes bayesianas y de programación probabilística:
el modelo oculto de Markov y la inferencia exacta sobre secuencias.

## Qué hay en esta carpeta

| Archivo | Qué es | ¿Se edita? |
|---|---|---|
| `enunciado.pdf` | El enunciado completo. Léelo primero. | no |
| `submission.py` | **El único archivo que editas y entregas:** arriba la sección de respuestas, abajo el código. | sí |
| `util.py` | El modelo, los datos y las utilidades de apoyo. | no |
| `filtro.py` | Corre el filtro completo sobre una secuencia grabada. | no |
| `grader.py` | Autograder con las pruebas que revisan tu código. Corre sin red. | no |
| `datos/` | Secuencias de observaciones grabadas. | no |

## Requisitos

Solo Python 3. No hace falta instalar nada más: la tarea usa la biblioteca
estándar.

## Antes de empezar

`COMO-TRABAJAR.pdf` trae las instrucciones generales: qué instalar, cómo abrir
una terminal en esta carpeta, qué significa el puntaje del corrector y los
errores más frecuentes. Sirve para todas las tareas del curso.

Un detalle que conviene saber de entrada: en Windows el intérprete se llama
`python` (o `py`), y en Linux y macOS suele ser `python3`. Los comandos de acá
usan `python`: si tu sistema responde «command not found», prueba con
`python3`.

## Cómo trabajar

Cada vez que completes una parte, corre el autograder desde esta carpeta:

```
python grader.py
```

Para ver el filtro andando sobre una secuencia completa, con el error paso a
paso:

```
python filtro.py
```

## Sobre el puntaje que informa el corrector

Toda la tarea se corrige de forma automática: los 100 puntos salen de
`submission.py`, sin partes que se revisen a mano. El autograder que recibes
comprueba **60 de esos 100 puntos**: son las pruebas que revisan tu código y te
sirven para depurar, porque te dicen exactamente qué celda o qué valor salió
distinto. Los 40 restantes los pone el corrector del curso, que lee la sección
de respuestas del comienzo de `submission.py` y vuelve a probar las mismas
funciones con otros datos y con una secuencia grabada que no viene en tu copia;
esas partes aparecen listadas como «pendiente», con su puntaje.

Llegar a 60/60 es condición necesaria y no suficiente. Escribe código que
resuelva el problema, no que calce con estos casos.

## Qué entregar

**Un solo archivo, `submission.py`**, con los tres bloques de código
implementados y con todas las constantes de su sección de respuestas
respondidas. No se entrega nada más.

No cambies los nombres de las clases, las firmas de las funciones ni los
nombres de las constantes: el corrector los busca por nombre. Los demás
archivos no se tocan y no se entregan; tampoco hay que subir datos, porque las
secuencias vienen en `datos/`.
