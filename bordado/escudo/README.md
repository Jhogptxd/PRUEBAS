# Escudo ESPE digitalizado para bordado

Digitalización del escudo de la **Universidad de las Fuerzas Armadas ESPE** a
archivos de bordado que Wilcom EmbroideryStudio abre directamente.

Los seis diseños llevan el logo completo, **incluido el renglón
`UNIVERSIDAD DE LAS FUERZAS ARMADAS` abajo**, como en el original.

> **Wilcom:** no se ejecutó. Es software comercial de Windows con licencia y
> este entorno es Linux. Los diseños se digitalizaron por código produciendo
> archivos de bordado estándar, que Wilcom lee, previsualiza y edita.

> **Uso del escudo:** es un emblema institucional registrado. Para prendas
> oficiales, uniformes o cualquier venta, pedí autorización a la ESPE. Esto
> resuelve la parte técnica, no el permiso.

## Sobre el .EMB

`.EMB` es el formato **nativo y propietario** de Wilcom. No tiene documentación
pública y **ninguna librería abierta lo escribe** — lo verifiqué: pyembroidery
no lo lee ni lo escribe, y no existe otro paquete que lo haga. Un `.EMB`
generado por fuera de Wilcom no puede existir de verdad.

Pero eso no te deja sin EMB. La diferencia real es qué guarda cada formato:

| | Qué guarda | Editable |
|---|---|---|
| `.DST` / `.PES` / `.VP3` | Puntadas ya calculadas | Sí, tras `Convert Stitches to Objects` |
| `.EMB` | **Objetos**: contornos, tipo de puntada, densidad | Nativo, todo recalculable |

Hay dos caminos, y conviene el segundo si querés objetos limpios:

**1. Rápido — desde los archivos de puntadas.**
`File → Open` el `.pes` → `Edit → Convert Stitches to Objects` →
`File → Save As` → `.EMB`. Tenés el diseño en minutos, con los objetos
derivados de las puntadas.

**2. Mejor — desde el vector, dejando que Wilcom digitalice.**
En `../salida/` está **`escudo_espe_vector_140mm.svg`**: el dibujo vectorial
del escudo, trazado desde las mismas máscaras que los archivos de puntadas, así
que la composición es idéntica.

- Importalo como artwork (`File → Insert Artwork`, o abrilo en el lado
  CorelDRAW de EmbroideryStudio) y usá **Auto-Digitize** sobre él.
- Wilcom crea los objetos con su propio motor y guardás un `.EMB` nativo con
  densidad, underlay y tipo de puntada totalmente editables.
- Si tu versión de Wilcom no importa SVG, está también
  `escudo_espe_vector_140mm.png` a 2000 px (363 dpi) para el
  auto-digitalizado desde bitmap. O convertí el SVG a `.EMF`/`.AI` con
  Inkscape o Illustrator, que Wilcom sí toma.

El vector tiene 2 447 nodos en 4 capas de color, y cada capa se verificó
rasterizándola de nuevo desde los polígonos y comparándola con su máscara:
**IoU 0.94 – 0.96**.


## Archivos

| Archivo | Diámetro | Puntadas | Cortes | Hilos | Uso |
|---|---|---|---|---|---|
| `escudo_espe_160mm_parche` | 160 mm | 24 318 | 317 | 7 | Espalda, parche |
| `escudo_espe_160mm_directo` | 160 mm | 8 643 | 299 | 6 | Espalda, sobre tela clara |
| **`escudo_espe_140mm_parche`** | 140 mm | 19 284 | 289 | 7 | **Recomendado**, parche |
| **`escudo_espe_140mm_directo`** | 140 mm | 7 210 | 275 | 6 | **Recomendado**, directo |
| `escudo_espe_100mm_parche` | 100 mm | 11 359 | 201 | 6 | Pecho / gorra, parche |
| `escudo_espe_100mm_directo` | 100 mm | 5 086 | 191 | 5 | Pecho / gorra, directo |

- **parche** lleva el disco blanco de fondo bordado: para hacer un parche o
  bordar sobre tela oscura.
- **directo** no lo lleva: la tela hace de fondo. Mucho menos puntada.

Cada uno en `.dst .pes .exp .jef .vp3` (máquina), `.col`/`.inf` (colores del
DST) y `*_vista.png` de vista previa.

## El renglón de abajo, y hasta dónde aguanta

El original mide 242 × 208 px y ahí el renglón inferior tiene **5 px de alto**.
Trazarlo da papilla, así que se descarta y se **recompone con tipografía
limpia**. Cuando a un tamaño dado el renglón queda por debajo del mínimo
legible, en vez de omitirlo se lo **agranda al mínimo y se lo sube** hacia el
centro del disco, donde la cuerda es más ancha y entra sin comprimirlo.

Lo que decide si un renglón se borda no es su altura sino el **ancho del astil**
(el grosor del palo de la letra). Por debajo de ~0.55 mm el hilo no sujeta y la
letra se deshace. El generador lo mide solo sobre la letra ya compuesta y avisa:

| Renglón | 100 mm | 140 mm | 160 mm |
|---|---|---|---|
| 1922 | 3.5 mm / astil 0.69 | 4.4 mm / astil 0.87 | 5.0 mm / astil 1.00 |
| ECUADOR | 3.5 mm / astil **0.55** | 3.6 mm / astil 0.73 | 4.1 mm / astil 0.83 |
| UNIVERSIDAD DE LAS FUERZAS ARMADAS | 3.5 mm / astil **0.52** | 3.7 mm / astil 0.73 | 4.2 mm / astil 0.83 |

**A 140 mm y 160 mm todo está holgado.** A 100 mm el renglón inferior queda con
astil de 0.52 mm, justo por debajo del límite: se borda, pero con hilo 60 y a
velocidad baja, y no perdona una entretela floja. Por eso **140 mm es el
tamaño recomendado**.

El **lema al pie** sigue omitido en los tres tamaños: mide 3 px en el original,
no hay puntada que lo represente, y recién sería cosible arriba de ~200 mm. Si
me pasás el texto exacto lo compongo.

## Dos decisiones que hacen que el renglón se lea

**Tipografía condensada, estirada — no una normal comprimida.** El renglón del
original tiene aspecto 21.7 (ancho de la frase ÷ altura de mayúscula).
LiberationSans-Bold tiene 30.7: para meterlo en el ancho del original hay que
comprimirlo un 29 %, y comprimir **adelgaza los astiles verticales**, que es lo
último que se puede permitir. BigShoulders-Bold tiene 18.3, así que hay que
estirarlo un 19 %, y estirar los **engrosa**. Mismo resultado de forma, astil
mucho más sano.

**El texto no se rellena como un área.** Un tatami en diagonal cruza la letra a
lo largo, tapa las contras y la vuelve un borrón. La capa de texto va aparte,
barrida a 0°, para que cada pasada cruce el astil vertical y funcione como un
satén: espaciado 0.30 mm, puntada máxima 3 mm, sin underlay y sin dilatar
(engrosar la máscara cierra las contras a esta altura de letra).

## Carta de hilos

| Orden | Color | Hex | Dónde |
|---|---|---|---|
| 1 | Blanco | `#FFFFFF` | Fondo del disco (solo versión parche) |
| 2 | Café oscuro | `#4A3B2A` | Cóndor, montaña, filete bajo ESPE |
| 3 | Rojo | `#A33A2E` | Banderas y campo del escudo |
| 4 | Oro | `#C6A44E` | Sol, barco, marco, ramas |
| 5 | Verde ESPE | `#3F6147` | Laureles, ESPE, los tres renglones, aro del borde |

## Cómo abrirlos en Wilcom

1. `File → Open`. Preferí **`.pes` o `.vp3`**: llevan el color adentro. Si abrís
   el `.dst`, dejá el `.col`/`.inf` en la misma carpeta.
2. Entran como archivo de puntadas. Para editar densidad o escalar con
   recálculo: **`Edit → Convert Stitches to Objects`**. Para llegar a un `.EMB`
   con objetos limpios, mirá la sección **Sobre el .EMB** más arriba.
3. **No escales más de ±10 %** sin convertir a objetos antes: la densidad no se
   recalcula sola. Y al achicar, el renglón inferior es lo primero que se cae —
   fijate en la tabla de astiles.

## Cómo está digitalizado

1. **Ampliación ×6** de la imagen y detección del disco del medallón.
2. **Separación de color en espacio Lab**, no en RGB: la distancia Lab es
   perceptual, así que el reparto entre hilos se parece a lo que ve el ojo.
3. **Limpieza morfológica.** Apertura con un disco del ancho mínimo de puntada
   para eliminar hilachas, y descarte de manchas por debajo del área mínima
   (3 mm² arriba de 140 mm, 4.5 mm² abajo). Una capa gris de descarte absorbe
   la sombra del original para que no caiga en el verde.
4. **Recorte al 90 % del radio:** el aro del original se descarta y el borde lo
   hace un aro de satén limpio.
5. **Relleno región por región**, en orden de vecino más cercano: underlay
   cruzado a 2.2 mm + tatami a 0.42 mm. Las regiones menores a 20 mm² van sin
   underlay, que ahí no sujeta nada y solo suma puntadas y un corte.
6. **Agrupación en carriles.** Las pasadas se encadenan siguiendo el solape
   entre filas, así cada brazo de una figura se cose entero. Sin esto, una
   región con huecos salta de lado en lado en cada fila: bajó los cortes de
   1103 a menos de 300.
7. **Capa de texto aparte**, con la puntada descrita más arriba.
8. **Ángulo de barrido distinto por hilo** (0°, 45°, 135°, 20°, 70°) para que
   las hileras no formen crestas alineadas entre colores.

## Verificación

- Los cinco formatos de máquina se releyeron y compararon contra el DST: mismo
  número de puntadas y mismas medidas en los seis diseños, **0 discrepancias**.
- El ancho de astil de cada renglón se mide por transformada de distancia sobre
  la letra ya compuesta, y el generador marca el que baja de 0.55 mm.

## Bastidor y consumo

| Diámetro | Bastidor mínimo | Tiempo aprox. (800 ppm, cortes incluidos) |
|---|---|---|
| 100 mm | 120 × 120 mm | 9 min directo / 17 min parche |
| 140 mm | 160 × 160 mm | 14 min directo / 29 min parche |
| 160 mm | 180 × 180 mm | 16 min directo / 35 min parche |

## Recomendaciones

- **Entretela:** cutaway para punto (polo, buzo), tearaway para tela plana.
- **Hilo:** poliéster o rayón 40. Para los renglones chicos, **hilo 60** mejora
  bastante la definición; a 100 mm es directamente necesario.
- **Tela oscura:** usá la versión *parche*, que trae el fondo blanco.
- **Prueba obligatoria:** bordá una muestra en un retazo de la misma tela antes
  de la prenda buena, y mirá el renglón inferior con lupa antes de seguir.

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

- `digitalizar.py` — armado de los diseños, composición y encaje del texto
- `vectorizar.py` — traza el SVG para importar en Wilcom (requiere
  `scikit-image`; `cairosvg` solo para el PNG de respaldo)
- `preparar.py` — disco, paleta Lab y limpieza morfológica
- `puntadas.py` — tatami, carriles, satén y pespunte
- `../vista.py` — vista previa fiel (Y hacia arriba)

Para otro tamaño, agregá el diámetro en `main()`: el texto se agranda al mínimo
y se reubica solo, y el generador te avisa si algún astil queda corto.
