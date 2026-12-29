# QuitoGeo — Resultados del reentrenamiento de deepparse

Fecha: 15-dic-2026. Tarea 3 del plan. Notebook: `notebooks/02_reentrenamiento.ipynb`.

## Qué se hizo

Se reentrenó deepparse con `train_deepparse.csv` (8000 filas) y `val_deepparse.csv` (1000 filas), usando las 25 etiquetas propias de QuitoGeo más `EOS`. Se entrenaron los dos modelos, `bpemb` y `fasttext`, en la GPU (RTX 3060 Laptop). La evaluación usa `test.jsonl` (1000) y `test_dificil.jsonl` (262), los mismos de la línea base.

## Resultado principal (F1 micro, 4 grupos)

| Herramienta | `test` | `test_dificil` |
|---|---|---|
| deepparse `bpemb` sin entrenar | 0.501 | 0.405 |
| deepparse `fasttext` sin entrenar | 0.480 | 0.384 |
| libpostal | 0.581 | 0.525 |
| `qg_bpemb` (reentrenado) | 0.713 | 0.553 |
| **`qg_fasttext` (reentrenado)** | **0.949** | **0.896** |

F1 por nivel de dificultad (`test`) de `qg_fasttext`: 0.999 / 0.994 / 0.980 / 0.939 / 0.896 (niveles 1 a 5). La mejor herramienta genérica, libpostal, da 0.724 / 0.665 / 0.604 / 0.533 / 0.525.

F1 por grupo de `qg_fasttext` en `test`: Calle 0.954, Numero 0.927, Unidad 0.965, Localidad 0.950. Los grupos más débiles de la línea base (Numero y Unidad) pasan de 0.11-0.47 a más de 0.92.

## Etiquetas finas de `qg_fasttext` (`test`)

La mayoría supera 0.87. Las excepciones son:

| Etiqueta | Tokens en `test` | F1 |
|---|---|---|
| `PlusCode` | 54 | 0.327 |
| `NumeroAntiguo` | 52 | 0.721 |
| `UrlMapa` | 79 | 0.767 |
| `RefPOI` | 890 | 0.845 |
| `O` | 2853 | 0.870 |

`PlusCode` es la única etiqueta que `qg_bpemb` resuelve mejor (0.645). Conviene revisarla antes de confiar en el parser para ese campo; la capa de regex de la arquitectura (decisión 2) puede cubrir `PlusCode` y `UrlMapa`, que tienen formato fijo.

## Qué costó llegar aquí (para no repetir)

1. **Preprocesamiento.** Al parsear, deepparse quita las comas y pasa a minúsculas; `retrain()` no lo hace. Se entrena con el mismo preprocesamiento (`preprocesadores` en `entrenamiento.json`), aplicado por token. Los tokens que quedan vacíos (una coma suelta) se descartan junto con su etiqueta; eran 749 filas de entrenamiento.
2. **Optimizador.** `retrain()` fija SGD sin momentum y no permite cambiarlo. Con SGD el entrenamiento era lento (exactitud de 37 % de validación tras 5 épocas, 45 % tras 30). Con learning rate 0.1 se desestabilizó. Se sustituye por Adam (`optimizador` en `entrenamiento.json`) con learning rate 0.001.
3. **`bpemb` frente a `fasttext`.** Con las mismas condiciones, `bpemb` llegó a 62 % de exactitud de validación tras 40 épocas y `fasttext` a 92.6 % tras 35. Con este dataset, `fasttext` es el modelo a usar.
4. **Memoria compartida.** Con `num_workers` altos hay que subir `ENTRENAMIENTO_SHM` (8gb). En `fasttext` `num_workers` se deja en 0, porque cada worker cargaría los embeddings por separado.

## Límites de estos números

- **El test es sintético y viene del mismo generador que el entrenamiento.** Por eso 0.949 mide qué tan bien aprendió el modelo la distribución del generador, no cuánto acierta con direcciones reales de Quito. La cifra honesta para presentar es la de direcciones reales, y esas se usan solo para test (límite del dataset).
- Los códigos de nomenclatura son sintéticos; el modelo aprende su forma, no su validez geográfica.
- La comparación con libpostal usa un mapeo a 4 grupos, porque las 25 etiquetas propias no existen en libpostal. `qg_*` se evalúa con sus etiquetas finas colapsadas a esos mismos grupos, para que la tabla sea comparable.
- Hubo sobreajuste leve en `fasttext`: la `val_loss` dejó de bajar hacia la época 26 y se guardó la época 35 (menor `val_loss`).
- La fila `EOS` en `bpemb` indica que el modelo emitió `EOS` dentro de una dirección; es un error del modelo, no del cálculo.

## Cómo reproducirlo

```bash
docker compose --profile entrenamiento run --rm entrenar python -u -m ml.entrenamiento.entrenar --modelos fasttext
docker compose run --rm --no-deps baseline python -u -m ml.baseline.ejecutar --herramientas qg_fasttext --forzar
```

Los checkpoints quedan en `data/modelos/<modelo>/retrained_<modelo>_address_parser.ckpt` y las predicciones en `data/baseline/pred__qg_<modelo>__<archivo>.jsonl`.
