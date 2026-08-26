#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Preparacion del escudo ESPE: recorte del disco, mapeo a paleta de hilos y
limpieza morfologica. Produce las mascaras binarias que luego se rellenan."""

import math
import numpy as np
from PIL import Image
from scipy import ndimage

# ------------------------------------------------------------------- paleta
# Orden = orden de bordado (del fondo hacia el detalle).
PALETA = [
    ("fondo",   "#FFFFFF"),
    ("cafe",    "#4A3B2A"),
    ("rojo",    "#A33A2E"),
    ("oro",     "#C6A44E"),
    ("verde",   "#3F6147"),
    ("sombra",  "#B9BCB6"),   # gris de la sombra del original: NO se borda
]


def hex_a_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# ------------------------------------------------------------ color -> Lab
def rgb_a_lab(arr):
    """arr: (...,3) en 0..255 -> Lab CIE. Distancia perceptual honesta."""
    a = arr.astype(float) / 255.0
    a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805],
                  [0.2126, 0.7152, 0.0722],
                  [0.0193, 0.1192, 0.9505]])
    xyz = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    d = 6.0 / 29.0
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4.0 / 29.0)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], axis=-1)


# ------------------------------------------------------------- preparacion
def cargar(ruta, escala=6):
    """Carga y amplia la imagen para que el trazado tenga resolucion util."""
    im = Image.open(ruta).convert("RGB")
    w, h = im.size
    return np.asarray(im.resize((w * escala, h * escala), Image.LANCZOS)).astype(int)


def disco(a, margen=0.995):
    """Mascara circular del medallon: descarta el fondo blanco de la foto."""
    h, w, _ = a.shape
    mx, mn = a.max(axis=2), a.min(axis=2)
    tinta = ~((mx > 232) & (mx - mn < 42))          # pixel con tinta real
    ys, xs = np.nonzero(tinta)
    cy, cx = (ys.min() + ys.max()) / 2.0, (xs.min() + xs.max()) / 2.0
    r = min(ys.max() - ys.min(), xs.max() - xs.min()) / 2.0 * margen
    Y, X = np.ogrid[:h, :w]
    return ((Y - cy) ** 2 + (X - cx) ** 2) <= r * r, (cy, cx, r)


def segmentar(a, mask_disco, mm_por_px, area_min_mm2=0.9, ancho_min_mm=0.55):
    """Mapea cada pixel al hilo mas cercano y limpia lo que no se puede coser."""
    lab_img = rgb_a_lab(a)
    lab_pal = rgb_a_lab(np.array([hex_a_rgb(h) for _, h in PALETA]))
    d = ((lab_img[:, :, None, :] - lab_pal[None, None, :, :]) ** 2).sum(axis=-1)
    idx = np.argmin(d, axis=-1)
    idx = np.where(mask_disco, idx, -1)

    # Suavizado: quita el ruido de compresion JPEG pixel a pixel.
    idx = ndimage.median_filter(idx, size=5)
    idx = np.where(mask_disco, idx, -1)

    r_px = max(1, int(round((ancho_min_mm / 2.0) / mm_por_px)))
    yy, xx = np.ogrid[-r_px:r_px + 1, -r_px:r_px + 1]
    disco_es = (xx * xx + yy * yy) <= r_px * r_px
    area_min_px = area_min_mm2 / (mm_por_px ** 2)

    capas = {}
    for i, (nombre, _) in enumerate(PALETA):
        m = idx == i
        if nombre != "fondo":
            # Apertura: elimina hilachas mas finas que la puntada minima.
            m = ndimage.binary_opening(m, structure=disco_es)
            etiq, n = ndimage.label(m)
            if n:
                areas = ndimage.sum(m, etiq, range(1, n + 1))
                chicos = np.nonzero(areas < area_min_px)[0] + 1
                if len(chicos):
                    m[np.isin(etiq, chicos)] = False
        capas[nombre] = m
    # El fondo tapa todo el disco: las capas de arriba se cosen encima.
    capas["fondo"] = mask_disco.copy()
    return capas, idx


def previsualizar(capas, ruta):
    """PNG de control: como quedo la separacion por hilos."""
    alto, ancho = capas["fondo"].shape
    out = np.full((alto, ancho, 3), 245, dtype=np.uint8)
    for nombre, h in PALETA:
        out[capas[nombre]] = hex_a_rgb(h)
    Image.fromarray(out).save(ruta)
