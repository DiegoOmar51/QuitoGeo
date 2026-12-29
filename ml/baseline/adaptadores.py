"""Adaptadores: cada uno devuelve, por registro, [(valor, etiqueta_nativa), ...]."""
from __future__ import annotations

from pathlib import Path

import requests


class AdaptadorLibpostal:
    def __init__(self, url_base: str, timeout: float, cfg: dict):
        self.url = url_base + cfg["ruta"]
        self.timeout = timeout
        self.campo = cfg["campo_consulta"]
        self.k_etiqueta = cfg["clave_etiqueta"]
        self.k_valor = cfg["clave_valor"]

    def parsear_lote(self, registros: list[dict]) -> list[list[tuple[str, str]]]:
        salida = []
        with requests.Session() as sesion:
            for r in registros:
                resp = sesion.post(self.url, json={self.campo: r["texto"]}, timeout=self.timeout)
                resp.raise_for_status()
                salida.append([(c[self.k_valor], c[self.k_etiqueta]) for c in resp.json()])
        return salida


class AdaptadorDeepparse:
    def __init__(self, modelo: str, dispositivo: str, cache: Path | None, lote: int,
                 ruta_modelo: Path | None = None):
        from deepparse.parser import AddressParser  # import tardío: es pesado

        kwargs = {"model_type": modelo, "device": dispositivo}
        if ruta_modelo:  # modelo reentrenado con etiquetas propias
            kwargs["path_to_retrained_model"] = str(ruta_modelo)
        if cache:
            kwargs["cache_dir"] = str(cache)
        self.parser = AddressParser(**kwargs)
        self.lote = lote

    def parsear_lote(self, registros: list[dict]) -> list[list[tuple[str, str]]]:
        entradas = [" ".join(r["tokens"]) for r in registros]
        parseadas = self.parser(entradas, batch_size=self.lote)
        if not isinstance(parseadas, list):  # con una sola entrada, deepparse no devuelve lista
            parseadas = [parseadas]
        return [[(tok, tag) for tok, tag in p.address_parsed_components] for p in parseadas]
