"""Reentrena deepparse con las 25 etiquetas de QuitoGeo.

Uso (dentro del contenedor GPU, desde la raíz del repo):
  python -u -m ml.entrenamiento.entrenar --verificar     # revisa datos, GPU y la API de deepparse; no entrena
  python -u -m ml.entrenamiento.entrenar                 # entrena los modelos de entrenamiento.json
  python -u -m ml.entrenamiento.entrenar --modelos bpemb
"""
from __future__ import annotations

import argparse
import csv
import inspect
import json
from pathlib import Path

from ml.baseline import ajustes

from .modelos import buscar_checkpoint


def cargar_preprocesadores(nombres: list[str]) -> list:
    """Resuelve por nombre las funciones de limpieza de deepparse (pre_processing.address_cleaner)."""
    from deepparse.pre_processing import address_cleaner

    return [getattr(address_cleaner, n) for n in nombres]


def usar_optimizador(nombre: str) -> None:
    """deepparse fija SGD dentro de retrain(); se sustituye el nombre que usa su módulo por otro de torch.optim."""
    import importlib

    import torch.optim

    modulo = importlib.import_module("deepparse.parser.address_parser")
    modulo.SGD = getattr(torch.optim, nombre)


def leer_pares(ruta: Path, columnas: dict, preprocesadores: list) -> list[tuple[str, list[str]]]:
    """Lee el CSV aplicando a cada token el mismo preprocesamiento que deepparse usa al parsear.

    Un token que queda vacío (p. ej. una coma suelta) se descarta junto con su etiqueta,
    porque deepparse tampoco lo verá al parsear.
    """
    pares = []
    with open(ruta, encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            etiquetas = json.loads(fila[columnas["etiquetas"]])
            tokens, tags = [], []
            for token, etiqueta in zip(fila[columnas["direccion"]].split(), etiquetas):
                for limpiar in preprocesadores:
                    token = limpiar(token)
                if token:
                    tokens.append(token)
                    tags.append(etiqueta)
            pares.append((" ".join(tokens), tags))
    return pares


def etiquetas_prediccion(mapeo: dict, eos: str) -> dict[str, int]:
    etiquetas = list(mapeo["quitogeo"].keys())
    indices = {e: i for i, e in enumerate(etiquetas)}
    indices[eos] = len(etiquetas)
    return indices


def validar(pares: list, nombre: str, conocidas: set[str]) -> None:
    desalineados = [i for i, (d, t) in enumerate(pares) if len(d.split()) != len(t)]
    if desalineados:
        raise SystemExit(f"[{nombre}] {len(desalineados)} filas con tokens != etiquetas (ej. fila {desalineados[0]})")
    desconocidas = {t for _, tags in pares for t in tags} - conocidas
    if desconocidas:
        raise SystemExit(f"[{nombre}] etiquetas fuera de mapeo_etiquetas.json: {sorted(desconocidas)}")


def contenedor(pares: list):
    from deepparse.dataset_container import ListDatasetContainer

    return ListDatasetContainer(pares, is_training_container=True)


def crear_parser(modelo: str, aj: ajustes.Ajustes):
    from deepparse.parser import AddressParser

    kwargs = {"model_type": modelo, "device": aj.entrenamiento_dispositivo}
    if aj.deepparse_cache:
        kwargs["cache_dir"] = str(aj.deepparse_cache)
    return AddressParser(**kwargs)


def informe(aj: ajustes.Ajustes, cfg: dict, train: list, val: list) -> None:
    import torch

    print(f"CUDA disponible: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"Dispositivo configurado: {aj.entrenamiento_dispositivo}")
    print(f"Filas train: {len(train)} | val: {len(val)}")
    con_coma = sum(1 for d, _ in train for tok in d.split() if "," in tok)
    print(f"Tokens de train con coma pegada: {con_coma} (si deepparse separa por comas, puede haber desalineación)")
    from deepparse.parser import AddressParser

    print("Firma de AddressParser.retrain:")
    for nombre, p in inspect.signature(AddressParser.retrain).parameters.items():
        print(f"  {nombre} = {p.default}")
    for modelo, params in cfg["parametros_retrain"].items():
        faltan = [k for k in params if k not in inspect.signature(AddressParser.retrain).parameters]
        print(f"Parámetros de '{modelo}' no soportados por esta versión: {faltan or 'ninguno'}")


def preparar_llamada(parser, params: dict, train: list, val: list, tags: dict, destino: Path):
    firma = inspect.signature(parser.retrain).parameters
    kw = dict(params)
    kw["prediction_tags"] = tags
    kw["logging_path"] = str(destino)
    if "val_dataset_container" in firma:
        kw["val_dataset_container"] = contenedor(val)
        kw["train_ratio"] = 1.0
        entrenamiento = contenedor(train)
    else:
        kw["train_ratio"] = len(train) / (len(train) + len(val))
        entrenamiento = contenedor(train + val)
    desconocidos = [k for k in kw if k not in firma]
    if desconocidos:
        raise SystemExit(f"Parámetros no soportados por retrain(): {desconocidos}. Ejecuta con --verificar.")
    return entrenamiento, kw


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelos", nargs="*", default=None)
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args()

    aj = ajustes.cargar()
    cfg = aj.entrenamiento()
    mapeo = aj.mapeo()
    limpieza = cargar_preprocesadores(cfg["preprocesadores"])
    train = leer_pares(aj.dir_datos / cfg["archivos"]["train"], cfg["columnas"], limpieza)
    val = leer_pares(aj.dir_datos / cfg["archivos"]["val"], cfg["columnas"], limpieza)
    conocidas = set(mapeo["quitogeo"])
    validar(train, "train", conocidas)
    validar(val, "val", conocidas)

    if a.verificar:
        informe(aj, cfg, train, val)
        return

    usar_optimizador(cfg["optimizador"])
    tags = etiquetas_prediccion(mapeo, cfg["etiqueta_fin_secuencia"])
    for modelo in a.modelos or cfg["modelos"]:
        print(f"[{modelo}] iniciando reentrenamiento ({len(train)} train, {len(val)} val)")
        parser = crear_parser(modelo, aj)
        destino = aj.dir_modelos / modelo
        destino.mkdir(parents=True, exist_ok=True)
        entrenamiento, kw = preparar_llamada(parser, cfg["parametros_retrain"][modelo], train, val, tags, destino)
        parser.retrain(entrenamiento, **kw)
        ckpt = buscar_checkpoint(aj.dir_modelos, modelo, cfg["patron_checkpoint"])
        print(f"[{modelo}] listo. Checkpoint: {ckpt or 'NO ENCONTRADO (revisa ' + str(destino) + ')'}")


if __name__ == "__main__":
    main()
