#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vectoriza el escudo ESPE a SVG, para que Wilcom lo digitalice el mismo.

Por que existe esto: el formato nativo de Wilcom es .EMB, propietario y sin
documentacion publica. Ninguna libreria abierta lo escribe, asi que un .EMB
generado por fuera no puede existir de verdad. Pero .EMB guarda OBJETOS
(contornos y parametros), no puntadas: la unica forma honesta de conseguir uno
con objetos editables es darle a Wilcom el dibujo vectorial y dejar que
digitalice y guarde el .EMB con su propio motor.

Traza las mismas mascaras que usa el generador de puntadas, asi que el vector
y los .DST/.PES salen de la composicion identica.

Verificacion: cada capa se vuelve a rasterizar desde los poligonos y se compara
contra su mascara con IoU (interseccion sobre union).
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from skimage import measure

_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _AQUI)
sys.path.insert(0, os.path.dirname(_AQUI))
import preparar as P
import digitalizar as D

DIAMETRO = 140.0
TOLERANCIA_PX = 1.1        # simplificacion Douglas-Peucker, en pixeles
AREA_MIN_PX = 12           # contornos mas chicos que esto son ruido
SALIDA = os.path.join(os.path.dirname(_AQUI), "salida")


def contornos(mask, tol=TOLERANCIA_PX):
    """Contornos simplificados de una mascara, en coordenadas (fila, columna)."""
    fuera = []
    for c in measure.find_contours(mask.astype(float), 0.5):
        c = measure.approximate_polygon(c, tolerance=tol)
        if len(c) < 4:
            continue
        # area por la formula del cordon de zapato
        area = 0.5 * abs(np.dot(c[:, 0], np.roll(c[:, 1], 1))
                         - np.dot(c[:, 1], np.roll(c[:, 0], 1)))
        if area >= AREA_MIN_PX:
            fuera.append(c)
    return fuera


def a_ruta(cs, cy, cx, r, mm_px):
    """Contornos -> atributo d de un path SVG, en milimetros.

    Todos los contornos de una capa van en un mismo path con fill-rule evenodd:
    asi los contornos interiores se vuelven huecos solos, sin tener que
    calcular quien esta dentro de quien.
    """
    x0, y0 = cx - r, cy - r
    partes = []
    for c in cs:
        pts = ["%.3f,%.3f" % ((col - x0) * mm_px, (fil - y0) * mm_px)
               for fil, col in c]
        partes.append("M" + " L".join(pts) + " Z")
    return " ".join(partes)


def iou(cs, mask, forma):
    """Rasteriza los poligonos con regla par-impar y los compara con la mascara."""
    acc = np.zeros(forma, bool)
    for c in cs:
        lienzo = Image.new("1", (forma[1], forma[0]), 0)
        ImageDraw.Draw(lienzo).polygon(
            [(float(col), float(fil)) for fil, col in c], fill=1)
        acc ^= np.asarray(lienzo, bool)          # XOR = huecos automaticos
    union = (acc | mask).sum()
    return (acc & mask).sum() / float(union) if union else 1.0


def main():
    print("Vectorizando el escudo a %.0f mm...\n" % DIAMETRO)
    capas, texto, md, cy, cx, r, mm_px, _ = D.componer(DIAMETRO)

    # El texto va con el verde: mismo hilo, mismo objeto de color.
    capas = dict(capas)
    capas["verde"] = capas["verde"] | texto

    forma = md.shape
    piezas, nodos_tot = [], 0
    for hilo, hexa in P.PALETA:
        if hilo in ("fondo", "sombra"):
            continue
        cs = contornos(capas[hilo])
        nodos = sum(len(c) for c in cs)
        nodos_tot += nodos
        print("  %-6s %3d contornos  %5d nodos  IoU %.3f"
              % (hilo, len(cs), nodos, iou(cs, capas[hilo], forma)))
        piezas.append('  <g id="%s"><path fill="%s" fill-rule="evenodd" d="%s"/></g>'
                      % (hilo, hexa, a_ruta(cs, cy, cx, r, mm_px)))

    d, rad = DIAMETRO, DIAMETRO / 2.0
    verde = dict(P.PALETA)["verde"]
    cafe = dict(P.PALETA)["cafe"]

    # Filete bajo ESPE y aro del borde: geometria exacta, no hace falta trazarlos.
    semi = D.FILETE[0] * d / 2.0
    yf = D.FILETE[1] * d
    piezas.append('  <g id="filete"><rect x="%.3f" y="%.3f" width="%.3f" '
                  'height="0.5" fill="%s"/></g>'
                  % (rad - semi, yf - 0.25, 2 * semi, cafe))
    piezas.append('  <g id="aro"><path fill="%s" fill-rule="evenodd" '
                  'd="M %.3f,%.3f a %.3f,%.3f 0 1,0 %.3f,0 a %.3f,%.3f 0 1,0 -%.3f,0 '
                  'M %.3f,%.3f a %.3f,%.3f 0 1,0 %.3f,0 a %.3f,%.3f 0 1,0 -%.3f,0 Z"/></g>'
                  % (verde, 0.0, rad, rad, rad, d, rad, rad, d,
                     2.0, rad, rad - 2, rad - 2, d - 4, rad - 2, rad - 2, d - 4))

    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%gmm" height="%gmm" '
           'viewBox="0 0 %g %g">\n'
           '  <title>Escudo ESPE - dibujo vectorial para digitalizar</title>\n'
           '  <g id="fondo"><circle cx="%g" cy="%g" r="%g" fill="#FFFFFF"/></g>\n'
           '%s\n</svg>\n'
           % (d, d, d, d, rad, rad, rad, "\n".join(piezas)))

    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "escudo_espe_vector_%dmm.svg" % int(d))
    with open(ruta, "w") as f:
        f.write(svg)
    print("\n  total %d nodos, %.1f KB" % (nodos_tot, len(svg) / 1024.0))
    print("  %s" % ruta)

    # PNG de alta resolucion: respaldo por si la version de Wilcom no importa
    # SVG y hay que ir por auto-digitalizado desde bitmap.
    png = ruta[:-4] + ".png"
    try:
        import cairosvg
        cairosvg.svg2png(url=ruta, write_to=png, output_width=2000,
                         background_color="white")
        print("  %s  (2000 px = 363 dpi a %.0f mm)" % (png, DIAMETRO))
    except Exception as exc:
        print("  ! sin PNG de respaldo: %s" % exc)


if __name__ == "__main__":
    main()
