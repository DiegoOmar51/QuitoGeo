"""Carga de ajustes desde .env y archivos JSON de configuración."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ / ".env")


def _requerida(nombre: str) -> str:
    valor = os.getenv(nombre)
    if valor is None or valor.strip() == "":
        raise RuntimeError(f"Falta la variable {nombre} en .env (ver .env.example)")
    return valor.strip()


def _opcional(nombre: str) -> str | None:
    valor = os.getenv(nombre)
    return valor.strip() if valor and valor.strip() else None


def _ruta(valor: str) -> Path:
    p = Path(valor)
    return p if p.is_absolute() else RAIZ / p


def _lista(valor: str) -> tuple[str, ...]:
    return tuple(x.strip() for x in valor.split(",") if x.strip())


def cargar_json(ruta: Path) -> dict:
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


@dataclass(frozen=True)
class Ajustes:
    dir_datos: Path
    dir_resultados: Path
    archivos_prueba: tuple[str, ...]
    max_registros: int | None
    ruta_mapeo: Path
    ruta_baseline: Path
    libpostal_url: str
    libpostal_timeout: float
    libpostal_espera: float
    libpostal_intervalo: float
    modelos_deepparse: tuple[str, ...]
    deepparse_dispositivo: str
    deepparse_cache: Path | None
    deepparse_lote: int
    dir_modelos: Path
    ruta_entrenamiento: Path
    entrenamiento_dispositivo: str

    def mapeo(self) -> dict:
        return cargar_json(self.ruta_mapeo)

    def entrenamiento(self) -> dict:
        return cargar_json(self.ruta_entrenamiento)

    def config(self) -> dict:
        return cargar_json(self.ruta_baseline)


def cargar() -> Ajustes:
    maximo = _opcional("MAX_REGISTROS")
    cache = _opcional("DEEPPARSE_CACHE_DIR")
    return Ajustes(
        dir_datos=_ruta(_requerida("DATA_DIR")),
        dir_resultados=_ruta(_requerida("RESULTS_DIR")),
        archivos_prueba=_lista(_requerida("TEST_FILES")),
        max_registros=int(maximo) if maximo else None,
        ruta_mapeo=_ruta(_requerida("MAPEO_ETIQUETAS")),
        ruta_baseline=_ruta(_requerida("AJUSTES_BASELINE")),
        libpostal_url=_requerida("LIBPOSTAL_URL").rstrip("/"),
        libpostal_timeout=float(_requerida("LIBPOSTAL_TIMEOUT")),
        libpostal_espera=float(_requerida("LIBPOSTAL_WAIT_SECONDS")),
        libpostal_intervalo=float(_requerida("LIBPOSTAL_WAIT_INTERVAL")),
        modelos_deepparse=_lista(_requerida("DEEPPARSE_MODELS")),
        deepparse_dispositivo=_requerida("DEEPPARSE_DEVICE"),
        deepparse_cache=_ruta(cache) if cache else None,
        deepparse_lote=int(_requerida("DEEPPARSE_BATCH_SIZE")),
        dir_modelos=_ruta(_requerida("MODELS_DIR")),
        ruta_entrenamiento=_ruta(_requerida("AJUSTES_ENTRENAMIENTO")),
        entrenamiento_dispositivo=_requerida("ENTRENAMIENTO_DEVICE"),
    )
