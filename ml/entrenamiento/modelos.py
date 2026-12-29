"""Localiza los checkpoints de los modelos reentrenados."""
from __future__ import annotations

from pathlib import Path


def buscar_checkpoint(dir_modelos: Path, modelo: str, patron: str) -> Path | None:
    carpeta = dir_modelos / modelo
    if not carpeta.is_dir():
        return None
    candidatos = sorted(carpeta.rglob(patron), key=lambda p: p.stat().st_mtime)
    return candidatos[-1] if candidatos else None
