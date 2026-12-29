"""Alinea los componentes que devuelve una herramienta con los tokens del dataset."""
from __future__ import annotations

import unicodedata


def normalizar(texto: str, cfg: dict) -> str:
    if cfg["minusculas"]:
        texto = texto.lower()
    if cfg["plegar_acentos"]:
        texto = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    quitar = set(cfg["quitar_caracteres"])
    return "".join(c for c in texto if c not in quitar)


def _buscar(seq: list[str], piezas: list[str], inicio: int, ocupado: list[bool]) -> int | None:
    n = len(piezas)
    for i in range(inicio, len(seq) - n + 1):
        if seq[i:i + n] == piezas and not any(ocupado[i:i + n]):
            return i
    return None


def alinear(tokens: list[str], componentes: list[tuple[str, str]], cfg: dict) -> list[str | None]:
    """Devuelve una etiqueta nativa (o None) por cada token del dataset.

    `componentes` es la salida de la herramienta, en orden: [(valor, etiqueta), ...].
    Cada valor se parte en piezas y se busca como secuencia de tokens, avanzando un cursor.
    """
    norm = [normalizar(t, cfg) for t in tokens]
    indices = [i for i, t in enumerate(norm) if t]
    seq = [norm[i] for i in indices]
    ocupado = [False] * len(seq)
    etiquetas: list[str | None] = [None] * len(seq)
    cursor = 0
    for valor, etiqueta in componentes:
        piezas = [p for p in (normalizar(x, cfg) for x in valor.split()) if p]
        if not piezas:
            continue
        pos = _buscar(seq, piezas, cursor, ocupado)
        if pos is None:
            pos = _buscar(seq, piezas, 0, ocupado)
        if pos is None:
            continue
        for k in range(len(piezas)):
            etiquetas[pos + k] = etiqueta
            ocupado[pos + k] = True
        cursor = pos + len(piezas)
    resultado: list[str | None] = [None] * len(tokens)
    for j, i in enumerate(indices):
        resultado[i] = etiquetas[j]
    return resultado
