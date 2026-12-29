# QuitoGeo

**La dirección como la escribes, entendida como en Quito.**

QuitoGeo recibe una dirección escrita como sea (abreviaturas, referencias, estilo WhatsApp) y separa sus partes: calle, código de nomenclatura, sector, referencia y más. La meta es llevarla hasta un punto exacto en el mapa, para logística y e-commerce.

## Frente a lo que ya existe

| Herramienta | Qué hace | En qué se enfoca QuitoGeo |
|---|---|---|
| Google Geocoding | Geocodificación global | Nomenclatura N/S/E/Oe y referencias locales |
| what3words | Código propio y cerrado de 3 palabras | La dirección que la gente ya escribe, con salida en Plus Code (planificado) |
| libpostal y deepparse | Parseo genérico de direcciones | Modelo reentrenado para Quito |

Solo libpostal y deepparse están medidos (ver resultados). La comparación con Google está pendiente.

## Con qué está hecho

- **Hoy:** Python, PyTorch, deepparse (embeddings `fasttext`), libpostal como línea base, Docker Compose y Jupyter.
- **Planificado:** ASP.NET Core (.NET 8), PostgreSQL + PostGIS, Nominatim y Photon sobre OpenStreetMap, Angular + MapLibre.

## El problema

Las herramientas genéricas no entienden la nomenclatura de Quito (`N34-56`, cuadrantes N/S/E/Oe) ni referencias como "frente al Supermaxi". En la logística de última milla, eso termina en entregas fallidas.

## Resultados

F1 micro sobre 4 grupos (calle, número, unidad, localidad):

| Herramienta | `test` (1000) | `test_dificil` (262) |
|---|---|---|
| deepparse `fasttext` sin entrenar | 0.480 | 0.384 |
| deepparse `bpemb` sin entrenar | 0.501 | 0.405 |
| libpostal | 0.581 | 0.525 |
| deepparse `bpemb` reentrenado | 0.713 | 0.553 |
| **deepparse `fasttext` reentrenado** | **0.949** | **0.896** |

**Importante:** los datos de prueba son sintéticos y salen del mismo generador que los de entrenamiento. Estas cifras **no** miden todavía el acierto con direcciones reales.

Detalle: [línea base](docs/QuitoGeo_Linea_Base_Resultados.md) y [reentrenamiento](docs/QuitoGeo_Reentrenamiento_Resultados.md).

## Pruébalo

QuitoGeo está en fase de pruebas controladas. Solo necesitas Git y Docker con Docker Compose. La primera ejecución descarga varios GB (imagen y vectores de `fasttext`).

1. Clona el repositorio, crea tu `.env` y la carpeta del modelo:

   ```bash
   git clone https://github.com/DiegoOmar51/QuitoGeo.git
   cd QuitoGeo
   ```

   Linux y macOS:

   ```bash
   cp .env.example .env
   mkdir -p data/modelos/fasttext
   ```

   Windows (CMD o PowerShell):

   ```bat
   copy .env.example .env
   mkdir data\modelos\fasttext
   ```

2. Descarga `retrained_fasttext_address_parser.ckpt` desde [Releases](../../releases) y colócalo en `data/modelos/fasttext/`.

3. Prueba una dirección:

   ```bash
   docker compose run --rm --no-deps baseline python -m ml.probar "Av. Amazonas N34-56 y Naciones Unidas, frente al parque La Carolina"
   ```

   Salida:

   ```text
   av.                       CallePrincipal
   amazonas                  CallePrincipal
   n34-56                    CodigoNomenclatura
   y                         O
   naciones                  CalleSecundaria
   unidas                    Sector
   frente                    RefRelacion
   al                        RefRelacion
   parque                    RefPOI
   la                        Sector
   carolina                  Sector
   ```

Si una dirección sale mal, abre un issue con el texto. **No incluyas nombres, teléfonos ni direcciones de personas.**

## Reproduce los resultados

1. Genera el dataset (10 000 direcciones; la ruta de salida es relativa a `synth/`):

   ```bash
   python synth/generador.py --n 10000 --seed 42 --salida ../data
   ```

2. Evalúa la línea base y, si tienes el modelo, el reentrenado:

   ```bash
   docker compose run --rm baseline
   ```

3. Mira las tablas en los notebooks, en `http://localhost:8888`:

   ```bash
   docker compose up -d notebook
   ```

4. Opcional: reentrena el modelo (requiere GPU NVIDIA; unos 25 minutos en una RTX 3060 Laptop):

   ```bash
   docker compose --profile entrenamiento run --rm entrenar python -u -m ml.entrenamiento.entrenar --modelos fasttext
   ```

## Qué falta

| Fase | Estado |
|---|---|
| Generador de direcciones sintéticas | Listo |
| Línea base (libpostal y deepparse) | Listo |
| Reentrenamiento de deepparse | Listo |
| Evaluación con direcciones reales | Pendiente |
| App de prueba | Pendiente |
| Geocodificación (punto lat/lng, Plus Code, nivel de confianza) | Pendiente |

## Limitaciones

- Todavía no devuelve coordenadas: solo separa las partes de la dirección.
- Los códigos de nomenclatura del dataset son sintéticos; las calles son reales.
- El sector solo distingue norte y sur, no está amarrado a la calle.
- El campo `PlusCode` falla mucho (F1 0.327).

## Estructura

```text
synth/       generador de direcciones sintéticas
ml/          evaluación, entrenamiento y prueba del parser
notebooks/   línea base y reentrenamiento
docs/        generador, muestras y resultados
data/        datos y modelos (no se versionan)
```
