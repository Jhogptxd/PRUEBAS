#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generacion de puntadas a partir de mascaras binarias.

Relleno tatami por barrido en un sistema de coordenadas rotado: no se rota la
imagen (eso pierde detalle), se rotan las coordenadas de los pixeles. Cada
franja se recorre en zigzag (boustrofedon) y se corta el hilo cuando el
traslado entre tramos supera el umbral, para no dejar hilos cruzando el diseno.
"""

import math
import numpy as np


def _linea(u1, u2, v, ca, sa, largo_max):
    """Puntos de una pasada recta en el marco rotado, respetando largo maximo."""
    n = max(1, int(math.ceil(abs(u2 - u1) / largo_max)))
    return [((u1 + (u2 - u1) * k / n) * ca - v * sa,
             (u1 + (u2 - u1) * k / n) * sa + v * ca) for k in range(n + 1)]


def _spans(mask, mm_px, origen, ca, sa, v, u1, u2, paso_u):
    """Tramos macizos que la linea de barrido (a la altura v) cruza en la mascara.

    Se muestrea la mascara sobre la linea exacta, no sobre la franja entera:
    de lo contrario, en un borde inclinado el tramo sobresale del contorno.
    """
    alto, ancho = mask.shape
    ox, oy = origen
    n = int(math.ceil((u2 - u1) / paso_u)) + 1
    if n < 2:
        return []
    u = u1 + np.arange(n) * paso_u
    col = np.rint(((u * ca - v * sa) - ox) / mm_px).astype(np.int64)
    fil = np.rint((oy - (u * sa + v * ca)) / mm_px).astype(np.int64)
    ok = (col >= 0) & (col < ancho) & (fil >= 0) & (fil < alto)
    dentro = np.zeros(n, bool)
    dentro[ok] = mask[fil[ok], col[ok]]

    bordes = np.diff(dentro.astype(np.int8))
    ini = list(np.flatnonzero(bordes == 1) + 1)
    fin = list(np.flatnonzero(bordes == -1))
    if dentro[0]:
        ini.insert(0, 0)
    if dentro[-1]:
        fin.append(n - 1)
    return [(u[i], u[f]) for i, f in zip(ini, fin)]


def _carriles(filas):
    """Agrupa las pasadas en carriles continuos siguiendo el solape entre filas.

    Sin esto, una region con huecos (la contra de una letra, el calado de una
    rama) hace que el barrido salte de un lado al otro en cada fila y cada
    salto se vuelve un corte de hilo. Siguiendo el solape, cada brazo de la
    figura se cose entero antes de pasar al siguiente.
    """
    carriles, activos = [], []
    for v, segs in filas:
        usados, siguientes = set(), []
        for u1, u2 in segs:
            mejor, mejor_ov = None, 0.0
            for c in activos:
                if id(c) in usados:
                    continue
                a1, a2 = c[-1][1], c[-1][2]
                ov = min(u2, a2) - max(u1, a1)
                if ov > mejor_ov:
                    mejor, mejor_ov = c, ov
            if mejor is None:
                mejor = []
                carriles.append(mejor)
            mejor.append((v, u1, u2))
            usados.add(id(mejor))
            siguientes.append(mejor)
        activos = siguientes            # los carriles sin fila se cierran solos
    return carriles


def tatami(mask, mm_px, ang_grados, espaciado=0.42, largo_max=4.0,
           tramo_min=1.0, salto_max=6.0, origen=(0.0, 0.0)):
    """Relleno tatami de una mascara.

    mask      : array bool (alto, ancho)
    mm_px     : milimetros por pixel
    ang_grados: angulo del barrido
    espaciado : separacion entre pasadas (densidad)
    largo_max : largo maximo de puntada
    tramo_min : tramos mas cortos que esto se descartan (ruido)
    salto_max : traslado que obliga a cortar hilo

    Devuelve una lista de elementos; cada elemento es una lista de puntos (mm)
    que se cosen de corrido. Entre elementos hay que insertar TRIM.
    """
    ys, xs = np.nonzero(mask)
    if xs.size == 0:
        return []

    ox, oy = origen
    X = xs * mm_px + ox
    Y = -(ys * mm_px) + oy                       # Y hacia arriba
    a = math.radians(ang_grados)
    ca, sa = math.cos(a), math.sin(a)
    U = X * ca + Y * sa
    V = -X * sa + Y * ca
    u1, u2 = U.min() - mm_px, U.max() + mm_px
    v_ini, v_fin = V.min(), V.max()
    paso_u = mm_px * 0.7

    # 1. Pasadas fila por fila.
    filas = []
    v = v_ini + espaciado / 2.0
    while v <= v_fin:
        segs = [s for s in _spans(mask, mm_px, origen, ca, sa, v, u1, u2, paso_u)
                if s[1] - s[0] >= tramo_min]
        if segs:
            filas.append((v, segs))
        v += espaciado
    if not filas:
        return []

    # 2. Carriles continuos, y 3. emision en zigzag dentro de cada carril.
    elementos, actual, ultimo = [], [], None
    for c in _carriles(filas):
        sentido = 1
        for vf, a, b in c:
            w1, w2 = (a, b) if sentido > 0 else (b, a)
            pts = _linea(w1, w2, vf, ca, sa, largo_max)
            if ultimo is not None and math.dist(ultimo, pts[0]) > salto_max:
                if len(actual) > 1:
                    elementos.append(actual)
                actual = []
            actual.extend(pts)
            ultimo = pts[-1]
            sentido = -sentido

    if len(actual) > 1:
        elementos.append(actual)
    return elementos


def relleno_con_base(mask, mm_px, ang, espaciado=0.42, largo_max=4.0,
                     tramo_min=0.8, salto_max=6.0, origen=(0.0, 0.0)):
    """Underlay en diagonal cruzada + relleno tatami encima.

    El underlay sujeta la tela y evita que el relleno se hunda; va abierto
    (2.2 mm) y perpendicular al relleno, como en una digitalizacion manual.
    """
    base = tatami(mask, mm_px, ang + 90.0, espaciado=2.2, largo_max=3.0,
                  tramo_min=max(tramo_min, 1.4), salto_max=salto_max,
                  origen=origen)
    enc = tatami(mask, mm_px, ang, espaciado=espaciado, largo_max=largo_max,
                 tramo_min=tramo_min, salto_max=salto_max, origen=origen)
    return base + enc


def aro_satin(cx, cy, r_ext, ancho=2.0, paso_grados=1.4):
    """Anillo de satin para el borde del medallon (acabado tipo parche)."""
    r_int = r_ext - ancho
    pts, a = [], 0.0
    while a <= 360.0 + 1e-6:
        rad = math.radians(a)
        c, s = math.cos(rad), math.sin(rad)
        pts.append((cx + r_int * c, cy + r_int * s))
        pts.append((cx + r_ext * c, cy + r_ext * s))
        a += paso_grados
    return [pts]


def pespunte_circulo(cx, cy, r, largo=2.5):
    """Pespunte circular: underlay del aro de satin."""
    n = max(24, int(round(2 * math.pi * r / largo)))
    return [[(cx + r * math.cos(2 * math.pi * i / n),
              cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]]


def relleno_por_region(mask, mm_px, ang, espaciado=0.42, largo_max=4.0,
                       tramo_min=0.8, salto_max=2.5, origen=(0.0, 0.0),
                       area_underlay_mm2=20.0):
    """Rellena cada region conexa por separado, en orden de vecino mas cercano.

    Tratar la capa entera como una sola mascara hace que el barrido viaje de
    una letra a otra dejando hilos cruzados. Region por region, cada traslado
    largo se vuelve un corte y el recorrido queda corto y limpio.
    """
    from scipy import ndimage as _nd

    etiq, n = _nd.label(mask)
    if n == 0:
        return []
    cajas = _nd.find_objects(etiq)
    centros = _nd.center_of_mass(mask, etiq, range(1, n + 1))
    if n == 1:
        centros = [centros[0]] if not isinstance(centros, list) else centros

    # Orden: vecino mas cercano desde arriba-izquierda, para acortar traslados.
    pend, orden, actual = set(range(n)), [], min(
        range(n), key=lambda i: centros[i][0] + centros[i][1])
    while pend:
        orden.append(actual)
        pend.discard(actual)
        if not pend:
            break
        cy, cx = centros[actual]
        actual = min(pend, key=lambda i: (centros[i][0] - cy) ** 2
                     + (centros[i][1] - cx) ** 2)

    ox, oy = origen
    elementos = []
    for k in orden:
        rec = cajas[k]
        sub = etiq[rec] == (k + 1)
        sub_origen = (ox + rec[1].start * mm_px, oy - rec[0].start * mm_px)
        # Una region chica no necesita base: el underlay solo agregaria un
        # corte de hilo y puntadas que no sujetan nada.
        if sub.sum() * mm_px ** 2 >= area_underlay_mm2:
            elementos += relleno_con_base(sub, mm_px, ang, espaciado=espaciado,
                                          largo_max=largo_max,
                                          tramo_min=tramo_min,
                                          salto_max=salto_max, origen=sub_origen)
        else:
            elementos += tatami(sub, mm_px, ang, espaciado=espaciado,
                                largo_max=largo_max, tramo_min=tramo_min,
                                salto_max=salto_max, origen=sub_origen)
    return elementos
