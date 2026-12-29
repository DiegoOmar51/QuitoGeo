"""Lectura y escritura de archivos .jsonl."""
from __future__ import annotations

import json
from pathlib import Path


def leer_jsonl(ruta: Path, maximo: int | None = None) -> list[dict]:
    registros = []
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            if maximo is not None and len(registros) >= maximo:
                break
            if linea.strip():
                registros.append(json.loads(linea))
    return registros


def escribir_jsonl(ruta: Path, registros: list[dict]) -> None:
    with open(ruta, "w", encoding="utf-8") as f:
        for r in registros:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
