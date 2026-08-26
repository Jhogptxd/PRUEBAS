#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vista previa fiel de un diseno de bordado.

pyembroidery dibuja su PNG con el eje Y hacia abajo (convencion raster), asi
que un diseno correcto se ve invertido. Este renderizador usa Y hacia arriba,
que es la convencion de la maquina y la que muestra Wilcom.
"""

from PIL import Image, ImageDraw


def render(bloques, ruta, ancho_objetivo=1000, margen=4.0,
           fondo=(252, 252, 250), grosor_mm=0.42, supersample=2):
    """bloques = [(color_hex, [elemento, ...]), ...] con puntos en milimetros."""
    pts = [p for _, els in bloques for e in els for p in e]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = min(xs) - margen, max(xs) + margen
    y0, y1 = min(ys) - margen, max(ys) + margen
    mm_px = (x1 - x0) / float(ancho_objetivo)

    s = supersample
    ancho = max(1, int((x1 - x0) / mm_px * s))
    alto = max(1, int((y1 - y0) / mm_px * s))
    im = Image.new("RGB", (ancho, alto), fondo)
    d = ImageDraw.Draw(im)
    w = max(1, int(round(grosor_mm / mm_px * s)))

    for color, els in bloques:
        rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
        for e in els:
            if len(e) < 2:
                continue
            # Y hacia arriba: la fila 0 del raster es el borde superior.
            d.line([((x - x0) / mm_px * s, (y1 - y) / mm_px * s) for x, y in e],
                   fill=rgb, width=w, joint="curve")

    im.resize((ancho // s, alto // s), Image.LANCZOS).save(ruta)
