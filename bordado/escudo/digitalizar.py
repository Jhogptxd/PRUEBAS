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
# Para el renglon largo se usa una condensada. Forzar el ancho del original
# con una fuente normal la comprime un 29 %, y comprimir adelgaza los astiles
# verticales justo donde el bordado no perdona; estirar una condensada los
# engrosa. Es la diferencia entre que el renglon se lea y que no.
FUENTE_CONDENSADA = "/mnt/skills/examples/canvas-design/canvas-fonts/BigShoulders-Bold.ttf"
FORMATOS = ("dst", "pes", "exp", "jef", "vp3", "col", "inf")

MM = 10.0
ESCALA = 6

# Altura de letra por debajo de la cual el texto no se borda legible. Es el
# limite practico del relleno chico, no una preferencia estetica: por debajo
# de esto el astil no llega al ancho minimo de puntada.
ALTO_MIN_TEXTO = 3.5
MARGEN_ARO = 3.0        # aro de saten (2 mm) + holgura

# Renglones del logo, medidos sobre el original en fraccion del diametro.
# (texto, ancho, alto de mayuscula, centro vertical, tope al subir, fuente)
# El tope es hasta donde puede subir el renglon para ganar cuerda sin chocar
# con lo que tiene encima.
TEXTOS = [
    ("1922",                               0.119, 0.0311, 0.614, 0.600, FUENTE),
    ("ECUADOR",                            0.176, 0.0259, 0.648, 0.640, FUENTE),
    ("UNIVERSIDAD DE LAS FUERZAS ARMADAS", 0.575, 0.0265, 0.838, 0.824,
     FUENTE_CONDENSADA),
]
SEPARACION = 0.006      # aire minimo entre renglones, en fraccion del diametro

# El texto chico no se rellena como un area. Un tatami en diagonal cruza la
# letra a lo largo, tapa las contras y la vuelve un borron; barriendo a 0 grados
# cada pasada cruza el astil vertical y funciona como un saten. Va sin underlay
# y sin dilatar: engrosar cierra las contras a esta altura de letra.
TEXTO_ANGULO = 0.0
TEXTO_ESPACIADO = 0.30
TEXTO_TRAMO_MIN = 0.25
TEXTO_LARGO_MAX = 3.0
TRAZO_MIN = 0.55        # ancho de astil por debajo del cual no sujeta

# Filete fino que en el original separa ESPE del renglon inferior.
FILETE = (0.560, 0.803)
# Lema al pie: 3 px en el original. No es recuperable a ningun tamano util.
BANDA_LEMA = (0.900, 1.000)

ANGULOS = {"fondo": 0.0, "cafe": 45.0, "rojo": 135.0, "oro": 20.0, "verde": 70.0}


# --------------------------------------------------------------------- texto
def render_texto(texto, ancho_px, alto_px, fuente=None, engrosar=0):
    """Rasteriza texto con altura de mayuscula exacta y el ancho pedido."""
    f = ImageFont.truetype(fuente or FUENTE, 220)
    x0, y0, x1, y1 = f.getbbox(texto)
    img = Image.new("L", (x1 - x0 + 20, y1 - y0 + 20), 0)
    ImageDraw.Draw(img).text((10 - x0, 10 - y0), texto, fill=255, font=f)
    m = np.asarray(img.crop(img.getbbox())
                   .resize((max(1, ancho_px), max(1, alto_px)), Image.LANCZOS)) > 110
    for _ in range(engrosar):
        m = ndimage.binary_dilation(m)
    return m


def ancho_trazo(m, mm_px):
    """Ancho medio del astil, en mm. Es lo que decide si el renglon se borda.

    La transformada de distancia da el radio del trazo en cada pixel; el
    percentil 75 sobre la tinta esquiva las esquinas y los extremos.
    """
    if not m.any():
        return 0.0
    d = ndimage.distance_transform_edt(m)
    return 2.0 * float(np.percentile(d[m], 75)) * mm_px


def encajar(fw, fh, fc, fc_tope, diametro):
    """Sube el renglon al minimo legible y lo ubica donde su ancho entre.

    Un renglon cerca del borde tiene poca cuerda disponible. Antes de
    condensarlo -- que es lo que arruina la legibilidad -- se lo sube hacia el
    centro, hasta `fc_tope`, que es donde empieza lo que tiene encima.
    Devuelve (ancho_mm, alto_mm, centro_final, se_movio).
    """
    alto = fh * diametro
    ancho = fw * diametro
    if alto < ALTO_MIN_TEXTO:                    # agrandar manteniendo forma
        ancho *= ALTO_MIN_TEXTO / alto
        alto = ALTO_MIN_TEXTO
    radio = diametro / 2.0 - MARGEN_ARO
    c = fc
    while True:
        d = abs(c - 0.5) * diametro + alto / 2.0
        cuerda = 2.0 * math.sqrt(max(radio * radio - d * d, 0.0))
        if ancho <= cuerda:
            return ancho, alto, c, c != fc
        if c <= fc_tope + 1e-9:                  # ya no hay a donde subir
            return cuerda, alto, c, True
        c = max(fc_tope, c - 0.002)


def separar(cajas):
    """Empuja hacia arriba los renglones que se pisan entre si."""
    for i in range(len(cajas) - 2, -1, -1):
        ancho, alto, c, mov, tope, d = cajas[i]
        _, alto_sig, c_sig, _, _, _ = cajas[i + 1]
        limite = c_sig - (alto_sig / 2.0) / d - SEPARACION - (alto / 2.0) / d
        if c > limite:
            cajas[i] = (ancho, alto, max(tope, limite), True, tope, d)
    return cajas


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
def componer(diametro, verboso=True):
    """Prepara las mascaras del logo a un diametro dado.

    Separa el color, limpia lo que no se puede coser y recompone los renglones
    de texto. Lo usan tanto el generador de puntadas como el de vectores, para
    que ambos partan exactamente de la misma composicion.

    Devuelve (capas, texto_limpio, disco, cy, cx, r, mm_px, subio_el_renglon).
    """
    a = P.cargar(ORIGEN, escala=ESCALA)
    md, (cy, cx, r) = P.disco(a)
    mm_px = diametro / (2.0 * r)

    area_min = 3.0 if diametro >= 140 else 4.5   # a menor tamano, menos detalle
    capas, _ = P.segmentar(a, md, mm_px, area_min_mm2=area_min, ancho_min_mm=0.50)

    arriba, alto = cy - r, 2.0 * r

    # El aro trazado del original estorba: el borde lo hace el satin limpio.
    Y, X = np.ogrid[:a.shape[0], :a.shape[1]]
    fuera = ((Y - cy) ** 2 + (X - cx) ** 2) > (0.90 * r) ** 2

    # Fuera todas las bandas de texto y el lema; despues se recomponen limpias.
    bandas = [(c - h * 1.5, c + h * 1.5) for _, _, h, c, _, _ in TEXTOS] + [BANDA_LEMA]
    for n in capas:
        if n == "fondo":
            continue
        capas[n][fuera] = False
        for f0, f1 in bandas:
            capas[n][int(arriba + f0 * alto):int(arriba + f1 * alto), :] = False

    texto_limpio = np.zeros_like(md)             # capa aparte: puntada distinta
    cajas = separar([encajar(fw, fh, fc, tope, diametro) + (tope, diametro)
                     for _, fw, fh, fc, tope, _ in TEXTOS])
    for (texto, fw, fh, fc, _, fuente), (ancho_mm, alto_mm, c, mov, _, _) in zip(
            TEXTOS, cajas):
        px = alto / diametro                     # pixeles de trabajo por mm
        m = render_texto(texto, max(1, int(round(ancho_mm * px))),
                         max(3, int(round(alto_mm * px))), fuente=fuente)
        pegar(texto_limpio, m, cx, arriba + c * alto)
        if verboso:
            trazo = ancho_trazo(m, mm_px)
            print("  %-34s alto %.1f mm  ancho %.1f mm  trazo %.2f mm%s%s"
                  % (texto, alto_mm, ancho_mm, trazo,
                     "  [subido]" if mov else "",
                     "  <-- BAJO EL MINIMO" if trazo < TRAZO_MIN else ""))
    if verboso:
        print("  lema al pie: omitido (3 px en el original, irrecuperable)")
    return capas, texto_limpio, md, cy, cx, r, mm_px, cajas[-1][3]


def construir(nombre, diametro, con_fondo, titulo):
    print("\n%s  (disco de %.0f mm)" % (titulo, diametro))
    capas, texto_limpio, md, cy, cx, r, mm_px, movido = componer(diametro)
    origen = (-cx * mm_px, cy * mm_px)           # centro del disco en (0,0)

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
        els = Q.relleno_por_region(
            m, mm_px, ANGULOS[hilo], espaciado=0.42, largo_max=4.0,
            tramo_min=0.80, salto_max=3.5, origen=origen,
            area_underlay_mm2=20.0)
        if hilo == "verde":                      # el texto va en el mismo hilo
            els += Q.relleno_por_region(
                texto_limpio, mm_px, TEXTO_ANGULO, espaciado=TEXTO_ESPACIADO,
                largo_max=TEXTO_LARGO_MAX, tramo_min=TEXTO_TRAMO_MIN,
                salto_max=2.0, origen=origen, area_underlay_mm2=1e9)
        bloques.append((hexa, els))

    # Filete bajo ESPE. Si el renglon inferior tuvo que subir, ocupa su lugar
    # y el filete ya no entra.
    if not movido:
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
    print("Altura minima de letra: %.1f mm | trazo minimo: 0.55 mm"
          % ALTO_MIN_TEXTO)
    d_min = max(h for _, _, h, _, _, _ in TEXTOS[1:])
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
