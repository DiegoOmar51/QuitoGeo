"""Espera a que libpostal esté listo antes de correr la línea base."""
from __future__ import annotations

import sys
import time

import requests

from . import ajustes


def main() -> None:
    aj = ajustes.cargar()
    cfg = aj.config()["libpostal"]
    url = aj.libpostal_url + cfg["ruta"]
    limite = time.monotonic() + aj.libpostal_espera
    while True:
        try:
            resp = requests.post(url, json={cfg["campo_consulta"]: "prueba"}, timeout=aj.libpostal_timeout)
            if resp.ok:
                print("libpostal listo")
                return
        except requests.exceptions.RequestException:
            pass
        if time.monotonic() > limite:
            print(f"libpostal no respondió en {aj.libpostal_espera:.0f} s ({url})")
            sys.exit(1)
        time.sleep(aj.libpostal_intervalo)


if __name__ == "__main__":
    main()
