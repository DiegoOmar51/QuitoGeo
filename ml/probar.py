"""Separa en partes una dirección con el modelo reentrenado.

Uso (desde la raíz del repo):
  python -m ml.probar "Av. Amazonas N34-56 y Naciones Unidas, frente al parque"
"""
from __future__ import annotations

import argparse

from ml.baseline import ajustes
from ml.baseline.adaptadores import AdaptadorDeepparse
from ml.entrenamiento.modelos import buscar_checkpoint


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("direccion", help="Dirección en texto libre, entre comillas")
    ap.add_argument("--modelo", default="fasttext", choices=["fasttext", "bpemb"])
    a = ap.parse_args()

    aj = ajustes.cargar()
    patron = aj.entrenamiento()["patron_checkpoint"]
    ckpt = buscar_checkpoint(aj.dir_modelos, a.modelo, patron)
    if ckpt is None:
        raise SystemExit(f"No hay modelo en {aj.dir_modelos / a.modelo}. Ver README, sección 'Pruébalo'.")

    parser = AdaptadorDeepparse(a.modelo, aj.deepparse_dispositivo, aj.deepparse_cache,
                                aj.deepparse_lote, ckpt)
    partes = parser.parsear_lote([{"tokens": a.direccion.split()}])[0]
    for token, etiqueta in partes:
        print(f"{token:<25} {etiqueta}")


if __name__ == "__main__":
    main()
