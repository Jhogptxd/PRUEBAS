#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Digitalizacion del escudo de la Universidad de las Fuerzas Armadas ESPE.

Convierte el logotipo en archivos de bordado que Wilcom EmbroideryStudio abre
directamente. El proceso replica lo que hace un auto-digitalizador serio:

  1. Amplia la imagen y detecta el disco del medallon.
  2. Mapea cada pixel al hilo mas cercano en espacio Lab (perceptual).
  3. Limpia morfologicamente lo que ninguna maquina puede coser: hilachas mas
     finas que la puntada minima y manchas mas chicas que el area minima.
  4. Descarta las bandas de texto (a 5 px de alto solo producirian papilla) y
     recompone con tipografia limpia las que superan ALTO_MIN_TEXTO.
  5. Rellena region por region con underlay cruzado + tatami, cortando el hilo
     cuando el traslado es largo.
  6. Cierra el borde con un aro de satin (acabado de parche).

Limite honesto: la imagen de origen mide 242x208 px. Lo que se descarta no se
descarta por comodidad, sino porque a ese tamano no hay puntada que lo
represente.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _AQUI)
sys.path.insert(0, os.path.dirname(_AQUI))     # vista.py es compartido
import preparar as P
import puntadas as Q
import vista as V
import pyembroidery
from pyembroidery import EmbPattern, JUMP, STITCH

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEN = os.path.join(BASE, "escudo_espe_original.jpg")
SALIDA = os.path.join(BASE, "salida")
FUENTE = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
# Sin png/svg: pyembroidery los dibuja con el eje Y hacia abajo y se ven
# volteados. La vista previa fiel la hace vista.py.
FORMATOS = ("dst", "pes", "exp", "jef", "vp3", "col", "inf")

MM = 10.0
ESCALA = 6

# Altura de letra por debajo de la cual el texto no se borda legible. Es el
# limite practico del satin/relleno chico, no una preferencia estetica.
ALTO_MIN_TEXTO = 3.5

# Renglones del logo, medidos sobre el original en fraccion del diametro.
# (texto, ancho, alto de mayuscula, centro vertical desde el borde superior)
TEXTOS = [
    ("1922",                               0.119, 0.0311, 0.614),
    ("ECUADOR",                            0.176, 0.0259, 0.648),
    ("UNIVERSIDAD DE LAS FUERZAS ARMADAS", 0.575, 0.0265, 0.838),
]
# Filete fino que en el original separa ESPE del renglon inferior.
FILETE = (0.560, 0.803)                        # ancho, altura
# Lema al pie: 3 px en el original. No es recuperable a ningun tamano util.
BANDA_LEMA = (0.900, 1.000)

ANGULOS = {"fondo": 0.0, "cafe": 45.0, "rojo": 135.0, "oro": 20.0, "verde": 70.0}


# --------------------------------------------------------------------- texto
def render_texto(texto, ancho_px, alto_px, engrosar=1):
    """Rasteriza texto con altura de mayuscula exacta y ancho condensado."""
    f = ImageFont.truetype(FUENTE, 220)
    x0, y0, x1, y1 = f.getbbox(texto)
    img = Image.new("L", (x1 - x0 + 20, y1 - y0 + 20), 0)
    ImageDraw.Draw(img).text((10 - x0, 10 - y0), texto, fill=255, font=f)
    m = np.asarray(img.crop(img.getbbox())
                   .resize((max(1, ancho_px), max(1, alto_px)), Image.LANCZOS)) > 110
    for _ in range(engrosar):
        m = ndimage.binary_dilation(m)
    return m


def pegar(destino, m, cx, cy):
    """Pega una mascara centrada en (cx, cy) del lienzo de trabajo."""
    h, w = m.shape
    y0, x0 = int(round(cy - h / 2.0)), int(round(cx - w / 2.0))
    y1, x1 = min(y0 + h, destino.shape[0]), min(x0 + w, destino.shape[1])
    y0, x0 = max(y0, 0), max(x0, 0)
    destino[y0:y1, x0:x1] |= m[:y1 - y0, :x1 - x0]


def bean(pts):
    """Pespunte triple: pasada de ida, vuelta e ida. Da una linea fina solida."""
    return pts + pts[::-1] + pts


# ---------------------------------------------------------------- escritura
def guardar(nombre, bloques, titulo):
    """bloques = [(color_hex, [elemento, ...]), ...] con puntos en milimetros."""
    p = EmbPattern()
    escritos = 0
    for color, elementos in bloques:
        elementos = [e for e in elementos if len(e) > 1]
        if not elementos:
            continue
        p.add_thread(color)
        if escritos:
            p.color_change()
        escritos += 1
        for j, pts in enumerate(elementos):
            if j:
                p.trim()
            p.add_stitch_absolute(JUMP, pts[0][0] * MM, pts[0][1] * MM)
            for x, y in pts:
                p.add_stitch_absolute(STITCH, x * MM, y * MM)
    p.end()
    p.metadata("name", titulo)

    os.makedirs(SALIDA, exist_ok=True)
    for ext in FORMATOS:
        try:
            pyembroidery.write(p, os.path.join(SALIDA, "%s.%s" % (nombre, ext)))
        except Exception as exc:
            print("   ! .%s: %s" % (ext, exc))

    n = sum(1 for s in p.stitches if s[2] == STITCH)
    cortes = sum(1 for s in p.stitches if s[2] == pyembroidery.TRIM)
    x0, y0, x1, y1 = p.bounds()
    print("  %-32s %6d puntadas  %4d cortes  %5.1f x %5.1f mm  %d hilos"
          % (nombre, n, cortes, (x1 - x0) / MM, (y1 - y0) / MM, len(p.threadlist)))
    return n


# ------------------------------------------------------------------- diseno
def construir(nombre, diametro, con_fondo, titulo):
    print("\n%s  (disco de %.0f mm)" % (titulo, diametro))

    a = P.cargar(ORIGEN, escala=ESCALA)
    md, (cy, cx, r) = P.disco(a)
    mm_px = diametro / (2.0 * r)
    origen = (-cx * mm_px, cy * mm_px)           # centro del disco en (0,0)

    area_min = 3.0 if diametro >= 140 else 4.5   # a menor tamano, menos detalle
    capas, _ = P.segmentar(a, md, mm_px, area_min_mm2=area_min, ancho_min_mm=0.50)

    arriba, alto = cy - r, 2.0 * r

    # El aro trazado del original estorba: el borde lo hace el satin limpio.
    Y, X = np.ogrid[:a.shape[0], :a.shape[1]]
    fuera = ((Y - cy) ** 2 + (X - cx) ** 2) > (0.90 * r) ** 2

    # Fuera todas las bandas de texto y el lema; despues se recompone lo que entre.
    bandas = [(c - h * 1.5, c + h * 1.5) for _, _, h, c in TEXTOS] + [BANDA_LEMA]
    for n in capas:
        if n == "fondo":
            continue
        capas[n][fuera] = False
        for f0, f1 in bandas:
            capas[n][int(arriba + f0 * alto):int(arriba + f1 * alto), :] = False

    puestos, omitidos = [], []
    for texto, fw, fh, fc in TEXTOS:
        alto_mm = fh * diametro
        if alto_mm < ALTO_MIN_TEXTO:
            omitidos.append("%s (%.1f mm)" % (texto.split()[0], alto_mm))
            continue
        m = render_texto(texto, int(round(fw * alto)), max(3, int(round(fh * alto))))
        pegar(capas["verde"], m, cx, arriba + fc * alto)
        puestos.append("%s (%.1f mm)" % (texto.split()[0], alto_mm))

    if puestos:
        print("  texto recompuesto: " + ", ".join(puestos))
    if omitidos:
        print("  omitido por debajo de %.1f mm: %s"
              % (ALTO_MIN_TEXTO, ", ".join(omitidos)))
    print("  lema al pie: omitido (3 px en el original, irrecuperable)")

    bloques = []
    for hilo, hexa in P.PALETA:
        if hilo == "sombra":          # capa de descarte, nunca se cose
            continue
        if hilo == "fondo":
            if not con_fondo:
                continue
            m = md.copy()
        else:
            m = capas[hilo]
        if not m.any():
            continue
        tramo_min = 0.45 if hilo == "verde" else 0.80
        esp = 0.40 if hilo == "verde" else 0.42
        bloques.append((hexa, Q.relleno_por_region(
            m, mm_px, ANGULOS[hilo], espaciado=esp, largo_max=4.0,
            tramo_min=tramo_min, salto_max=3.5, origen=origen,
            area_underlay_mm2=20.0)))

    # Filete bajo ESPE, en el color oscuro del original.
    if diametro * TEXTOS[2][2] >= ALTO_MIN_TEXTO:
        semi = FILETE[0] * diametro / 2.0
        yf = (0.5 - FILETE[1]) * diametro
        cafe = dict(P.PALETA)["cafe"]
        bloques.append((cafe, [bean([(-semi, yf), (semi, yf)])]))

    # Borde: pespunte de base + aro de satin.
    rad = diametro / 2.0
    verde = dict(P.PALETA)["verde"]
    bloques.append((verde, Q.pespunte_circulo(0, 0, rad - 1.0)
                    + Q.aro_satin(0, 0, rad, ancho=2.0)))

    V.render(bloques, os.path.join(SALIDA, nombre + "_vista.png"))
    return guardar(nombre, bloques, titulo)


def main():
    print("Digitalizando el escudo ESPE...")
    print("Altura minima de letra aceptada: %.1f mm" % ALTO_MIN_TEXTO)
    d_min = max(h for _, _, h, _ in TEXTOS[1:])
    print("Diametro minimo para que entre TODO el texto: %.0f mm"
          % math.ceil(ALTO_MIN_TEXTO / d_min))
    for diam, etiqueta in ((160.0, "espalda"), (140.0, "minimo completo"),
                           (100.0, "pecho / gorra")):
        for fondo, modo in ((True, "parche"), (False, "directo")):
            construir("escudo_espe_%dmm_%s" % (int(diam), modo), diam, fondo,
                      "Escudo ESPE %d mm - %s (%s)" % (int(diam), modo, etiqueta))
    print("\nListo. Archivos en: %s" % SALIDA)


if __name__ == "__main__":
    main()
