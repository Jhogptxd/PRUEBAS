# Escudo ESPE digitalizado para bordado

Digitalización del escudo de la **Universidad de las Fuerzas Armadas ESPE** a
archivos de bordado que Wilcom EmbroideryStudio abre directamente.

> **Wilcom:** no se ejecutó. Es software comercial de Windows con licencia y
> este entorno es Linux. Los diseños se digitalizaron por código produciendo
> archivos de bordado estándar, que Wilcom lee, previsualiza y edita.

> **Uso del escudo:** es un emblema institucional registrado. Para prendas
> oficiales, uniformes o cualquier venta, pedí autorización a la ESPE. Esto
> resuelve la parte técnica, no el permiso.

## El límite de origen, sin adornos

La imagen de partida mide **242 × 208 px**. Es una foto chica, no un vector.
Eso fija el techo de calidad: el escudo del Ecuador ocupa unos 105 × 80 px, y
cada elemento (cóndor, barco, sol, hacha) queda en pocos píxeles.

Alturas reales de cada renglón en el original, y a cuánto equivalen bordados:

| Renglón | En el original | 100 mm | 140 mm | 160 mm |
|---|---|---|---|---|
| ESPE | 24 px | 12.4 mm | 17.4 mm | 19.9 mm |
| 1922 | 6 px | 3.1 mm | 4.4 mm | 5.0 mm |
| ECUADOR | 5 px | 2.6 mm | 3.6 mm | 4.1 mm |
| UNIVERSIDAD DE LAS FUERZAS ARMADAS | 5 px | 2.6 mm | 3.7 mm | 4.2 mm |
| Lema al pie | 3 px | 1.6 mm | 2.2 mm | 2.5 mm |

El criterio aplicado es objetivo, no estético: **por debajo de 3.5 mm de altura
de letra el texto no se borda legible**, así que se omite. De ahí salen dos
conclusiones:

- **Diámetro mínimo para que entre todo el texto: 133 mm.** Por eso existe la
  versión de 140 mm.
- **El lema al pie se omite en todos los tamaños.** A 3 px no hay puntada que
  lo represente; habría que rehacerlo sabiendo el texto exacto, y recién sería
  cosible arriba de ~200 mm.

Los renglones que sí entran **no se trazan de la foto**: se descartan y se
recomponen con tipografía limpia. Trazar 5 px de alto da papilla; recomponer da
letras nítidas.

## Archivos

Seis diseños, en `../salida/`:

| Archivo | Diámetro | Puntadas | Cortes | Hilos | Uso |
|---|---|---|---|---|---|
| `escudo_espe_160mm_parche` | 160 mm | 23 785 | 291 | 7 | Espalda, parche |
| `escudo_espe_160mm_directo` | 160 mm | 8 110 | 273 | 6 | Espalda, sobre tela clara |
| `escudo_espe_140mm_parche` | 140 mm | 18 806 | 264 | 7 | Mínimo con todo el texto, parche |
| `escudo_espe_140mm_directo` | 140 mm | 6 732 | 250 | 6 | Mínimo con todo el texto, directo |
| `escudo_espe_100mm_parche` | 100 mm | 9 942 | 136 | 6 | Pecho / gorra, parche |
| `escudo_espe_100mm_directo` | 100 mm | 3 669 | 126 | 5 | Pecho / gorra, directo |

- **parche** lleva el disco blanco de fondo bordado: es para hacer un parche o
  para bordar sobre tela oscura.
- **directo** no lo lleva: la tela hace de fondo. Mucho menos puntada.
- Las versiones de **100 mm no llevan 1922, ECUADOR ni el renglón inferior**,
  por lo de arriba. Queda el escudo del Ecuador + ESPE.

Cada uno en `.dst .pes .exp .jef .vp3` (máquina), `.col`/`.inf` (colores del
DST) y `.svg`/`.png`. Además `*_vista.png` es la vista previa fiel.

> El `.png` que escribe pyembroidery dibuja el eje Y hacia abajo, así que se ve
> invertido. **Los archivos de máquina están bien.** Para juzgar el diseño usá
> el `*_vista.png`, que respeta la convención de la máquina y de Wilcom.

## Carta de hilos

| Orden | Color | Hex | Dónde |
|---|---|---|---|
| 1 | Blanco | `#FFFFFF` | Fondo del disco (solo versión parche) |
| 2 | Café oscuro | `#4A3B2A` | Cóndor, montaña, filete bajo ESPE |
| 3 | Rojo | `#A33A2E` | Banderas y campo del escudo |
| 4 | Oro | `#C6A44E` | Sol, barco, marco, ramas |
| 5 | Verde ESPE | `#3F6147` | Laureles, ESPE, texto, aro del borde |

## Cómo abrirlos en Wilcom

1. `File → Open`. Preferí **`.pes` o `.vp3`**: llevan el color adentro. Si abrís
   el `.dst`, dejá el `.col`/`.inf` en la misma carpeta.
2. Entran como archivo de puntadas. Para editar densidad o escalar con
   recálculo: **`Edit → Convert Stitches to Objects`**.
3. **No escales más de ±10 %** sin convertir a objetos antes: la densidad no se
   recalcula sola y el relleno se abre o se apelmaza.

## Cómo está digitalizado

1. **Ampliación ×6** de la imagen y detección del disco del medallón.
2. **Separación de color en espacio Lab**, no en RGB: la distancia Lab es
   perceptual, así que el reparto entre hilos se parece a lo que ve el ojo.
3. **Limpieza morfológica.** Apertura con un disco del ancho mínimo de puntada
   para eliminar hilachas, y descarte de manchas por debajo del área mínima
   (3 mm² arriba de 140 mm, 4.5 mm² abajo). Hay además una capa gris de
   descarte que absorbe la sombra del original para que no caiga en el verde.
4. **Recorte al 90 % del radio:** el aro del original se descarta y el borde lo
   hace un aro de satén limpio.
5. **Relleno región por región**, en orden de vecino más cercano: underlay
   cruzado a 2.2 mm + tatami a 0.42 mm (0.40 en el texto). Las regiones
   menores a 20 mm² van sin underlay, que ahí no sujeta nada y solo suma
   puntadas y un corte.
6. **Agrupación en carriles.** Las pasadas se encadenan siguiendo el solape
   entre filas, así cada brazo de una figura se cose entero. Sin esto, una
   región con huecos salta de lado en lado en cada fila: es lo que bajó los
   cortes de 1103 a 291.
7. **Ángulo de barrido distinto por hilo** (0°, 45°, 135°, 20°, 70°) para que
   las hileras no formen crestas alineadas entre colores.

## Verificación

Los cinco formatos de máquina se releyeron y compararon contra el DST: mismo
número de puntadas y mismas medidas en los seis diseños, 0 discrepancias.

## Bastidor y consumo

| Diámetro | Bastidor mínimo | Tiempo aprox. (800 ppm) |
|---|---|---|
| 100 mm | 120 × 120 mm | 5 min directo / 13 min parche |
| 140 mm | 160 × 160 mm | 8 min directo / 24 min parche |
| 160 mm | 180 × 180 mm | 10 min directo / 30 min parche |

Sumá ~1 s por corte de hilo.

## Recomendaciones

- **Entretela:** cutaway para punto (polo, buzo), tearaway para tela plana.
- **Hilo:** poliéster o rayón 40. Para el texto chico de las versiones de 140 y
  160 mm, hilo 60 mejora bastante la definición.
- **Tela oscura:** usá la versión *parche*, que trae el fondo blanco.
- **Prueba obligatoria:** bordá una muestra en un retazo de la misma tela antes
  de la prenda buena, sobre todo por el renglón inferior.

## Lo que mejoraría el resultado de verdad

Conseguir el **logo vectorial oficial** (`.ai`, `.eps`, `.pdf` o `.svg`) del
manual de marca de la ESPE. Con un vector desaparecen todos los límites de esta
página: el lema al pie se puede bordar, el cóndor y el barco recuperan su
dibujo, y el escudo se puede hacer legible bastante más chico. Si lo conseguís,
pasámelo y lo redigitalizo.

## Regenerar

```bash
pip install pyembroidery pillow numpy scipy
python3 bordado/escudo/digitalizar.py
```

- `digitalizar.py` — armado de los diseños y composición del texto
- `preparar.py` — disco, paleta Lab y limpieza morfológica
- `puntadas.py` — tatami, carriles, satén y pespunte
- `vista.py` — vista previa fiel (Y hacia arriba)

Para otro tamaño, agregá el diámetro en `main()`; el texto que no llegue a
`ALTO_MIN_TEXTO` se omite solo.
