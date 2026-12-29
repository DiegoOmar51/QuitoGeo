# QuitoGeo — Línea base: libpostal y deepparse sin entrenar

> **Fecha:** 14-dic-2026 · **Objetivo:** medir cuánto fallan las herramientas genéricas con direcciones quiteñas, antes de reentrenar.

## 1. Cómo se midió

- **Datos:** `test.jsonl` (1.000 direcciones) y `test_dificil.jsonl` (262, solo nivel 5), generados con `--n 10000 --seed 42`.
- **Herramientas:** libpostal (servicio REST en Docker) y deepparse preentrenado con los modelos `bpemb` y `fasttext`.
- **Comparación:** token a token, en 4 grupos gruesos (`Calle`, `Numero`, `Unidad`, `Localidad`). El mapeo está en `ml/baseline/config/mapeo_etiquetas.json`.
- **Tokens sin equivalente:** las etiquetas de QuitoGeo que las herramientas no tienen (calle secundaria, conjunto, edificio, referencias, notas, teléfono, etc.) se excluyen del F1 y se reportan aparte.
- **Reproducir:** `docker compose up -d --build` y abrir `notebooks/01_linea_base.ipynb`.

## 2. Resultados

### F1 por grupo

| Archivo | Herramienta | Calle | Numero | Unidad | Localidad | Micro |
|---|---|---|---|---|---|---|
| test | deepparse_bpemb | 0.540 | 0.107 | 0.031 | 0.624 | 0.501 |
| test | deepparse_fasttext | 0.503 | 0.151 | 0.109 | 0.615 | 0.480 |
| test | libpostal | 0.654 | 0.468 | 0.788 | 0.427 | **0.581** |
| test_dificil | deepparse_bpemb | 0.449 | 0.122 | 0.045 | 0.487 | 0.405 |
| test_dificil | deepparse_fasttext | 0.427 | 0.171 | 0.058 | 0.441 | 0.384 |
| test_dificil | libpostal | 0.610 | 0.423 | 0.683 | 0.362 | **0.525** |

### F1 micro por nivel de dificultad (`test`)

| Herramienta | Nivel 1 | Nivel 2 | Nivel 3 | Nivel 4 | Nivel 5 |
|---|---|---|---|---|---|
| deepparse_bpemb | 0.627 | 0.645 | 0.562 | 0.454 | 0.405 |
| deepparse_fasttext | 0.581 | 0.628 | 0.539 | 0.436 | 0.384 |
| libpostal | 0.724 | 0.665 | 0.604 | 0.533 | 0.525 |

### Cobertura

| Archivo | Tokens | Sin equivalente | % |
|---|---|---|---|
| test | 17.156 | 6.707 | 39.1 % |
| test_dificil | 5.196 | 2.062 | 39.7 % |

## 3. Conclusiones

1. **La nomenclatura es el punto ciego.** deepparse reconoce `N26-45` con F1 de 0.11 a 0.17; libpostal llega a 0.47. Justifica la capa regex de `CodigoNomenclatura`.
2. **libpostal es la mejor línea base** (F1 micro 0.58 en `test`, 0.53 en `test_dificil`). Es fuerte en `Unidad` (0.79) y débil en `Localidad` (0.43), donde deepparse rinde mejor (~0.62).
3. **Todo empeora con la dificultad.** libpostal baja de 0.72 (nivel 1) a 0.53 (nivel 5); bpemb de 0.63 a 0.41.
4. **El 39 % de los tokens no tiene etiqueta equivalente.** No quedan sin etiquetar: bpemb, por ejemplo, clasifica `CalleSecundaria`, `Conjunto` y `Edificio` como `Calle`.
5. **Consistencia:** la columna "nivel 5" de `test` coincide con `test_dificil` en las tres herramientas, lo que indica que la alineación y las métricas son coherentes.

## 4. Salvedades

- El dataset es sintético y los códigos de nomenclatura no están verificados.
- El mapeo a grupos gruesos es una decisión de diseño. En particular, `Province → Localidad` en deepparse puede mover el resultado de `Localidad`.
- No se diagnosticó por qué libpostal rinde poco en `Localidad`; requiere revisar errores concretos.
- Un F1 cercano a 0.5 no significa "no funciona": significa que funciona a medias y no cubre casi la mitad de lo que QuitoGeo necesita etiquetar.
