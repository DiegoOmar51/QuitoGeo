"""Métricas token a token sobre grupos gruesos de etiquetas."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field


@dataclass
class Conteos:
    tp: Counter = field(default_factory=Counter)
    fp: Counter = field(default_factory=Counter)
    fn: Counter = field(default_factory=Counter)
    sin_eq: dict = field(default_factory=lambda: defaultdict(Counter))
    tokens_total: int = 0
    tokens_sin_eq: int = 0


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def evaluar(registros: list[dict], mapeo: dict, herramienta: str) -> Conteos:
    """Compara `oro` (etiquetas QuitoGeo) con `pred` (etiquetas nativas de la herramienta).

    Los tokens cuyo oro no tiene equivalente se excluyen del F1 y se cuentan aparte.
    """
    familia = herramienta.partition("_")[0]
    mapa_oro = mapeo["quitogeo"]
    mapa_herr = mapeo["herramientas"][familia]
    if mapa_herr == "quitogeo":  # modelo reentrenado: ya predice etiquetas de QuitoGeo
        mapa_herr = mapa_oro
    grupos = mapeo["grupos"]
    g_sin_eq, g_o, g_otro = mapeo["grupo_sin_equivalente"], mapeo["grupo_sin_etiqueta"], mapeo["grupo_otro"]

    c = Conteos()
    for r in registros:
        for fino, nativa in zip(r["oro"], r["pred"]):
            if fino not in mapa_oro:
                raise KeyError(f"Etiqueta QuitoGeo sin mapear: {fino}")
            g_oro = mapa_oro[fino]
            g_pred = g_o if nativa is None else mapa_herr.get(nativa, g_otro)
            c.tokens_total += 1
            if g_oro == g_sin_eq:
                c.tokens_sin_eq += 1
                c.sin_eq[fino][g_pred] += 1
                continue
            for g in grupos:
                if g_oro == g and g_pred == g:
                    c.tp[g] += 1
                elif g_pred == g:
                    c.fp[g] += 1
                elif g_oro == g:
                    c.fn[g] += 1
    return c


def evaluar_fino(registros: list[dict], etiqueta_o: str) -> tuple[Counter, Counter, Counter]:
    """F1 por cada etiqueta de QuitoGeo (solo para modelos que predicen esas etiquetas)."""
    tp, fp, fn = Counter(), Counter(), Counter()
    for r in registros:
        for oro, nativa in zip(r["oro"], r["pred"]):
            pred = etiqueta_o if nativa is None else nativa
            if oro == pred:
                tp[oro] += 1
            else:
                fn[oro] += 1
                fp[pred] += 1
    return tp, fp, fn
