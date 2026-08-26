#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generador de DESTELLOS (sparkles / brillos) para bordado a maquina.

Digitaliza cada destello con tecnica real de puntada:
  1) Underlay (base) de pespunte por el eje de cada rayo -> estabiliza la tela.
  2) Satin conico de doble pasada -> cobertura pareja y regreso al centro,
     asi los rayos se encadenan sin saltos ni cortes entre ellos.
  3) Ojal (ring satin) en el centro -> cierra el punto de union de los rayos.
  4) TRIM entre destellos independientes -> sin hilos de traslado colgando.

Salida: DST, PES, EXP, JEF, VP3 (maquina) + SVG y PNG (vista previa).
Todos esos formatos los abre Wilcom EmbroideryStudio directamente.

Unidades internas: milimetros. Se convierten a 1/10 mm al escribir.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vista as V
import pyembroidery
from pyembroidery import EmbPattern, JUMP, STITCH

# ---------------------------------------------------------------- constantes
MM = 10.0                 # 1 mm = 10 unidades de bordado
PASO_SATIN = 0.70         # avance por pasada (densidad final ~0.35 mm)
PASO_UNDERLAY = 2.00      # largo de puntada del pespunte de base
ANCHO_MIN = 0.28          # semi-ancho minimo del satin, en mm (bajo esto no sujeta)
ORO = "#E8B42A"
PLATA = "#C9CCD1"

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
# col/inf = colores que acompanan al DST. Sin png/svg: pyembroidery los dibuja
# con el eje Y hacia abajo y se ven volteados; la vista fiel la hace vista.py.
FORMATOS = ("dst", "pes", "exp", "jef", "vp3", "col", "inf")


# ------------------------------------------------------------ geometria base
def perfil_ancho(t, w0, pico=0.14, conicidad=1.15):
    """Semi-ancho del rayo en la posicion t (0 = centro, 1 = punta).

    Angosto en el centro, maximo cerca del arranque y conico concavo hasta la
    punta: es la silueta clasica del destello. Se aplica un piso de ANCHO_MIN
    para que la parte fina siga siendo un satin que la maquina pueda coser.
    """
    if t <= 0.0 or t >= 1.0:
        return 0.0
    if t < pico:
        w = w0 * (t / pico)
    else:
        w = w0 * (((1.0 - t) / (1.0 - pico)) ** conicidad)
    return max(w, ANCHO_MIN)


def rayo_underlay(cx, cy, ang, largo, paso=PASO_UNDERLAY):
    """Pespunte de ida y vuelta por el eje del rayo (queda tapado por el satin)."""
    ca, sa = math.cos(ang), math.sin(ang)
    util = largo * 0.94
    n = max(2, int(round(util / paso)))
    ida = [(cx + ca * util * i / n, cy + sa * util * i / n) for i in range(n + 1)]
    return ida + ida[-2::-1]


def rayo_satin(cx, cy, ang, largo, w0, paso=PASO_SATIN):
    """Satin conico en doble pasada: sale del centro, llega a la punta y vuelve.

    La segunda pasada va desfasada medio paso, asi que duplica la densidad en
    vez de repisar las mismas puntadas, y termina donde empezo.
    """
    ca, sa = math.cos(ang), math.sin(ang)
    nx, ny = -sa, ca
    n = max(4, int(round(largo / paso)))
    pts = []
    lado = 1

    for i in range(n + 1):                      # ida: centro -> punta
        t = i / n
        w = perfil_ancho(t, w0)
        d = t * largo
        pts.append((cx + ca * d + nx * w * lado, cy + sa * d + ny * w * lado))
        lado = -lado

    for i in range(n, -1, -1):                  # vuelta: punta -> centro
        t = max(0.0, (i - 0.5) / n)
        w = perfil_ancho(t, w0)
        d = t * largo
        pts.append((cx + ca * d + nx * w * lado, cy + sa * d + ny * w * lado))
        lado = -lado

    return pts


def ojal(cx, cy, r_int, r_ext, paso_grados=9.0):
    """Anillo de satin (eyelet) para cerrar el centro del destello."""
    pts = []
    a = 0.0
    while a <= 360.0 + 1e-6:
        rad = math.radians(a)
        c, s = math.cos(rad), math.sin(rad)
        pts.append((cx + r_int * c, cy + r_int * s))
        pts.append((cx + r_ext * c, cy + r_ext * s))
        a += paso_grados
    return pts


def destello(cx=0.0, cy=0.0, largo=12.5, n_rayos=4, prop_corto=None,
             ancho_rel=0.17, rot=math.pi / 2.0):
    """Un destello completo, como UN solo elemento continuo de puntadas.

    largo       : longitud del rayo largo, en mm (el destello mide 2*largo)
    n_rayos     : cantidad de rayos
    prop_corto  : si se indica, los rayos impares miden largo*prop_corto
    ancho_rel   : semi-ancho maximo del rayo como fraccion de su longitud
    rot         : rotacion inicial (pi/2 = primer rayo hacia arriba)
    """
    base, satin = [], []
    for k in range(n_rayos):
        ang = rot + 2.0 * math.pi * k / n_rayos
        largo_k = largo if (prop_corto is None or k % 2 == 0) else largo * prop_corto
        base += rayo_underlay(cx, cy, ang, largo_k)
        satin += rayo_satin(cx, cy, ang, largo_k, largo_k * ancho_rel)
    r = largo * ancho_rel * 0.70
    satin += ojal(cx, cy, r * 0.35, r)
    return base + satin


# ------------------------------------------------------------------ escritura
def guardar(nombre, bloques, titulo):
    """bloques = [(color_hex, [elemento, elemento, ...]), ...]

    Cada `elemento` es una lista de puntos en mm y se cose de corrido; entre
    elementos se inserta TRIM + JUMP para que no quede hilo de traslado.
    """
    patron = EmbPattern()
    for indice_color, (color, elementos) in enumerate(bloques):
        patron.add_thread(color)
        if indice_color > 0:
            patron.color_change()
        for indice_elem, puntos in enumerate(elementos):
            if indice_elem > 0:
                patron.trim()
            x0, y0 = puntos[0]
            patron.add_stitch_absolute(JUMP, x0 * MM, y0 * MM)
            for x, y in puntos:
                patron.add_stitch_absolute(STITCH, x * MM, y * MM)
    patron.end()
    patron.metadata("name", titulo)

    os.makedirs(CARPETA, exist_ok=True)
    V.render(bloques, os.path.join(CARPETA, nombre + "_vista.png"),
             ancho_objetivo=900)
    for ext in FORMATOS:
        destino = os.path.join(CARPETA, "%s.%s" % (nombre, ext))
        try:
            pyembroidery.write(patron, destino)
        except Exception as exc:                      # PNG/SVG son opcionales
            print("   ! no se pudo escribir .%s (%s)" % (ext, exc))

    puntadas = sum(1 for s in patron.stitches if s[2] == STITCH)
    saltos = sum(1 for s in patron.stitches if s[2] == pyembroidery.TRIM)
    x0, y0, x1, y1 = patron.bounds()
    print("%-30s %5d puntadas  %2d cortes  %5.1f x %5.1f mm  %d color(es)"
          % (nombre, puntadas, saltos, (x1 - x0) / MM, (y1 - y0) / MM,
             len(patron.threadlist)))


# -------------------------------------------------------------------- disenos
def main():
    print("Generando destellos...\n")

    guardar("destello_4puntas_25mm",
            [(ORO, [destello(largo=12.5, n_rayos=4, ancho_rel=0.17)])],
            "Destello 4 puntas")

    guardar("destello_6puntas_22mm",
            [(ORO, [destello(largo=11.0, n_rayos=6, ancho_rel=0.15)])],
            "Destello 6 puntas")

    guardar("destello_8puntas_30mm",
            [(ORO, [destello(largo=15.0, n_rayos=8, prop_corto=0.45, ancho_rel=0.14)])],
            "Destello 8 puntas")

    guardar("destello_estrella_16_40mm",
            [(ORO, [destello(largo=20.0, n_rayos=16, prop_corto=0.32, ancho_rel=0.10)])],
            "Destello estrella 16 rayos")

    # Constelacion: uno grande en oro + satelites en plata (cada uno con corte).
    grande = destello(0, 0, largo=16.0, n_rayos=8, prop_corto=0.42, ancho_rel=0.14)
    satelites = [destello(cx, cy, largo=largo, n_rayos=4, ancho_rel=0.19)
                 for cx, cy, largo in ((-26, 18, 7.0), (24, 22, 5.5),
                                       (30, -8, 8.0), (-30, -14, 6.0),
                                       (-8, 30, 4.0), (12, -30, 5.0),
                                       (-20, -32, 3.5))]
    guardar("constelacion_destellos_80mm",
            [(ORO, [grande]), (PLATA, satelites)],
            "Constelacion de destellos")

    # Muestrario: los cuatro destellos en un solo bastidor.
    muestrario = [
        destello(-22, 22, largo=12.5, n_rayos=4, ancho_rel=0.17),
        destello(22, 22, largo=11.0, n_rayos=6, ancho_rel=0.15),
        destello(-22, -22, largo=15.0, n_rayos=8, prop_corto=0.45, ancho_rel=0.14),
        destello(22, -22, largo=20.0, n_rayos=16, prop_corto=0.32, ancho_rel=0.10),
    ]
    guardar("muestrario_destellos", [(ORO, muestrario)], "Muestrario de destellos")

    print("\nListo. Archivos en: %s" % CARPETA)


if __name__ == "__main__":
    main()
