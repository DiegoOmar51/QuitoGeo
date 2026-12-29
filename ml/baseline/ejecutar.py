"""Corre las herramientas sin entrenar sobre los archivos de prueba y guarda las predicciones.

Uso (desde la raíz del repo):
  python -m ml.baseline.ejecutar
  python -m ml.baseline.ejecutar --herramientas libpostal deepparse_bpemb --forzar
"""
from __future__ import annotations

import argparse
from pathlib import Path

import requests

from . import ajustes
from .adaptadores import AdaptadorDeepparse, AdaptadorLibpostal
from .alineacion import alinear
from .datos import escribir_jsonl, leer_jsonl
from ml.entrenamiento.modelos import buscar_checkpoint


def construir(nombre: str, aj: ajustes.Ajustes, cfg: dict, ent: dict):
    familia, _, modelo = nombre.partition("_")
    if familia == "libpostal":
        return AdaptadorLibpostal(aj.libpostal_url, aj.libpostal_timeout, cfg["libpostal"])
    if familia == ent["prefijo_herramienta"] and modelo:
        ckpt = buscar_checkpoint(aj.dir_modelos, modelo, ent["patron_checkpoint"])
        if ckpt is None:
            raise FileNotFoundError(f"No hay checkpoint de '{modelo}' en {aj.dir_modelos / modelo}")
        return AdaptadorDeepparse(modelo, aj.deepparse_dispositivo, aj.deepparse_cache, aj.deepparse_lote, ckpt)
    if familia == "deepparse" and modelo:
        return AdaptadorDeepparse(modelo, aj.deepparse_dispositivo, aj.deepparse_cache, aj.deepparse_lote)
    raise ValueError(f"Herramienta desconocida: {nombre}")


def ruta_prediccion(aj: ajustes.Ajustes, cfg: dict, herramienta: str, archivo: str) -> Path:
    sep = cfg["separador_archivo_prediccion"]
    return aj.dir_resultados / f"{cfg['prefijo_archivo_prediccion']}{sep}{herramienta}{sep}{Path(archivo).stem}.jsonl"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--herramientas", nargs="*", default=None,
                    help="Por defecto: libpostal y un deepparse_<modelo> por cada modelo de DEEPPARSE_MODELS")
    ap.add_argument("--forzar", action="store_true", help="Recalcula aunque ya exista la predicción")
    a = ap.parse_args()

    aj = ajustes.cargar()
    cfg = aj.config()
    ent = aj.entrenamiento()
    reentrenados = [f"{ent['prefijo_herramienta']}_{m}" for m in ent["modelos"]
                    if buscar_checkpoint(aj.dir_modelos, m, ent["patron_checkpoint"])]
    todas = ["libpostal"] + [f"deepparse_{m}" for m in aj.modelos_deepparse] + reentrenados
    aj.dir_resultados.mkdir(parents=True, exist_ok=True)

    for nombre in a.herramientas or todas:
        pendientes = [f for f in aj.archivos_prueba
                      if a.forzar or not ruta_prediccion(aj, cfg, nombre, f).exists()]
        if not pendientes:
            print(f"[{nombre}] ya calculado, se omite (usa --forzar para repetir)")
            continue
        try:
            adaptador = construir(nombre, aj, cfg, ent)
        except Exception as e:  # modelo no descargable, deepparse no instalado, etc.
            print(f"[{nombre}] no se pudo iniciar: {e}")
            continue
        for archivo in pendientes:
            registros = leer_jsonl(aj.dir_datos / archivo, aj.max_registros)
            print(f"[{nombre}] {archivo}: {len(registros)} registros...")
            try:
                componentes = adaptador.parsear_lote(registros)
            except requests.exceptions.RequestException as e:
                print(f"[{nombre}] falló la conexión: {e}")
                break
            salida = [{
                "id": r["id"], "dificultad": r["dificultad"], "tipo": r["tipo"],
                "tokens": r["tokens"], "oro": r["etiquetas"],
                "pred": alinear(r["tokens"], comp, cfg["normalizacion"]),
            } for r, comp in zip(registros, componentes)]
            escribir_jsonl(ruta_prediccion(aj, cfg, nombre, archivo), salida)
            print(f"[{nombre}] {archivo}: listo")


if __name__ == "__main__":
    main()
