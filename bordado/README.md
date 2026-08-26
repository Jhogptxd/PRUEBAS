# Bordado

Dos trabajos: los **destellos** (abajo) y el **escudo ESPE** digitalizado,
documentado aparte en [`escudo/README.md`](escudo/README.md).

---

# Destellos para bordado

Diseños de **destellos** (sparkles / brillos) digitalizados y exportados a los
formatos de bordado que **Wilcom EmbroideryStudio** abre directamente.

> **Nota sobre Wilcom:** EmbroideryStudio es software comercial de Windows y
> requiere licencia, así que no se ejecutó para generar esto. Los diseños se
> digitalizaron por código (Python + `pyembroidery`) produciendo archivos de
> bordado estándar, que Wilcom lee, previsualiza y permite editar como
> cualquier otro diseño.

## Diseños

| Archivo | Tamaño | Puntadas | Colores | Descripción |
|---|---|---|---|---|
| `destello_4puntas_25mm` | 25 × 25 mm | 286 | 1 | Destello clásico de 4 puntas |
| `destello_6puntas_22mm` | 19 × 22 mm | 352 | 1 | Destello de 6 rayos iguales |
| `destello_8puntas_30mm` | 30 × 30 mm | 434 | 1 | 4 rayos largos + 4 cortos |
| `destello_estrella_16_40mm` | 40 × 40 mm | 930 | 1 | Estrella de 16 rayos alternados |
| `constelacion_destellos_80mm` | 74 × 70 mm | 1716 | 2 | Destello grande en oro + 7 satélites en plata |
| `muestrario_destellos` | 79 × 77 mm | 2002 | 1 | Los cuatro destellos en un solo bastidor |

Todos entran en bastidor de 100 × 100 mm.

## Formatos exportados

Cada diseño se exporta en:

- **Máquina:** `.dst` (Tajima), `.pes` (Brother), `.exp` (Melco), `.jef` (Janome), `.vp3` (Husqvarna/Pfaff)
- **Colores del DST:** `.col` y `.inf` — el DST no guarda colores; dejá estos
  archivos junto al `.dst` y Wilcom toma la carta de colores automáticamente.
- **Vista previa:** `*_vista.png`, renderizada por `vista.py`.

> No se exportan el PNG ni el SVG de pyembroidery: los dibuja con el eje Y
> hacia abajo, así que se ven verticalmente invertidos. Los archivos de máquina
> están bien; para juzgar un diseño usá el `*_vista.png`.

## Cómo abrirlos en Wilcom EmbroideryStudio

1. `File → Open` y elegí el archivo. Para editar, preferí **`.pes` o `.vp3`**:
   conservan la información de color dentro del archivo.
2. Si abrís el `.dst`, mantené el `.col`/`.inf` en la misma carpeta.
3. Wilcom los abre como puntadas ("stitch file"). Para volver a convertirlos en
   objetos editables (cambiar densidad, escalar con recálculo), usá
   **`Edit → Convert Stitches to Objects`**.
4. Escalá dentro de Wilcom si necesitás otro tamaño; al pasar de ±20 % conviene
   convertir a objetos primero para que recalcule la densidad.

## Cómo están digitalizados

Cada destello se cose en este orden, igual que una digitalización manual:

1. **Underlay** — pespunte de ida y vuelta por el eje de cada rayo, al 94 % de
   su largo. Estabiliza la tela y evita que el satín se hunda.
2. **Satín cónico de doble pasada** — cada rayo sale del centro hacia la punta
   y vuelve, con la segunda pasada desfasada medio paso. Así duplica la
   densidad en vez de repisar las mismas puntadas y termina donde empezó, de
   modo que los rayos se encadenan **sin saltos ni cortes entre ellos**.
3. **Ojal central** — anillo de satín que cierra el punto de unión de los rayos.
4. **TRIM** entre destellos independientes, para que no queden hilos de
   traslado colgando.

Parámetros clave (en `generar_destellos.py`):

- `PASO_SATIN = 0.70` mm por pasada → **densidad final ≈ 0.35 mm**, dentro del
  rango normal de satín (0.35–0.45 mm).
- `ANCHO_MIN = 0.28` mm de semi-ancho: piso para que la parte fina del rayo
  siga siendo un satín que la máquina pueda coser y que sujete el hilo.
- `perfil_ancho()` define la silueta: angosto en el centro, máximo al 14 % del
  rayo y cónico cóncavo hasta la punta.

## Regenerar o crear variantes

```bash
pip install pyembroidery
python3 bordado/generar_destellos.py
```

Para un destello a medida, dentro de `main()`:

```python
guardar("mi_destello",
        [(ORO, [destello(largo=18.0, n_rayos=8, prop_corto=0.4, ancho_rel=0.13)])],
        "Mi destello")
```

- `largo` — largo del rayo en mm (el destello mide el doble)
- `n_rayos` — cantidad de rayos
- `prop_corto` — proporción de los rayos cortos alternados (`None` = todos iguales)
- `ancho_rel` — semi-ancho máximo como fracción del largo del rayo; bajalo
  cuando subas `n_rayos`, si no los rayos se enciman en el centro

## Recomendaciones de bordado

- **Hilo:** rayón o poliéster 40. Si usás metálico (oro/plata), bajá la
  velocidad a ~600 ppm y usá aguja metálica 90/14.
- **Entretela:** cutaway para tejido de punto, tearaway para tela plana.
- **Destellos chicos:** por debajo de ~12 mm de largo de rayo el satín queda
  muy fino; subí `ancho_rel` a 0.19–0.22.
