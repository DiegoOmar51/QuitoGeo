"""Tablas de la línea base a partir de las predicciones guardadas."""
from __future__ import annotations

import pandas as pd

from . import ajustes
from .datos import leer_jsonl
from .metricas import evaluar, evaluar_fino, prf


def cargar() -> dict:
    aj = ajustes.cargar()
    cfg = aj.config()
    pref, sep = cfg["prefijo_archivo_prediccion"], cfg["separador_archivo_prediccion"]
    preds = {}
    for ruta in sorted(aj.dir_resultados.glob(f"{pref}{sep}*.jsonl")):
        _, herramienta, archivo = ruta.stem.split(sep, 2)
        preds[(herramienta, archivo)] = leer_jsonl(ruta)
    if not preds:
        raise RuntimeError(f"No hay predicciones en {aj.dir_resultados}. Corre: python -m ml.baseline.ejecutar")
    return {"mapeo": aj.mapeo(), "preds": preds}


def _micro(c, grupos) -> float:
    return prf(sum(c.tp[g] for g in grupos), sum(c.fp[g] for g in grupos), sum(c.fn[g] for g in grupos))[2]


def tabla_f1_por_grupo(datos: dict) -> pd.DataFrame:
    grupos = datos["mapeo"]["grupos"]
    filas = []
    for (herr, arch), regs in datos["preds"].items():
        c = evaluar(regs, datos["mapeo"], herr)
        fila = {"archivo": arch, "herramienta": herr}
        for g in grupos:
            fila[g] = prf(c.tp[g], c.fp[g], c.fn[g])[2]
        fila["micro"] = _micro(c, grupos)
        filas.append(fila)
    return pd.DataFrame(filas).set_index(["archivo", "herramienta"])


def tabla_f1_por_nivel(datos: dict) -> pd.DataFrame:
    grupos = datos["mapeo"]["grupos"]
    filas = []
    for (herr, arch), regs in datos["preds"].items():
        fila = {"archivo": arch, "herramienta": herr}
        for nivel in sorted({r["dificultad"] for r in regs}):
            c = evaluar([r for r in regs if r["dificultad"] == nivel], datos["mapeo"], herr)
            fila[f"nivel {nivel}"] = _micro(c, grupos)
        filas.append(fila)
    return pd.DataFrame(filas).set_index(["archivo", "herramienta"])


def cobertura(datos: dict) -> pd.DataFrame:
    """Porcentaje de tokens del oro cuya etiqueta no tiene equivalente en las herramientas."""
    filas, vistos = [], set()
    for (herr, arch), regs in datos["preds"].items():
        if arch in vistos:
            continue
        vistos.add(arch)
        c = evaluar(regs, datos["mapeo"], herr)
        filas.append({"archivo": arch, "tokens": c.tokens_total, "tokens_sin_equivalente": c.tokens_sin_eq,
                      "pct_sin_equivalente": c.tokens_sin_eq / c.tokens_total if c.tokens_total else 0.0})
    return pd.DataFrame(filas).set_index("archivo")


def tabla_sin_equivalente(datos: dict) -> pd.DataFrame:
    """Qué predijo cada herramienta en los tokens sin equivalente."""
    g_o = datos["mapeo"]["grupo_sin_etiqueta"]
    filas = []
    for (herr, arch), regs in datos["preds"].items():
        c = evaluar(regs, datos["mapeo"], herr)
        for fino, dist in sorted(c.sin_eq.items()):
            total = sum(dist.values())
            filas.append({"archivo": arch, "herramienta": herr, "etiqueta": fino, "tokens": total,
                          "pct_sin_etiqueta": dist[g_o] / total,
                          "grupo_mas_frecuente": dist.most_common(1)[0][0]})
    return pd.DataFrame(filas).set_index(["archivo", "herramienta", "etiqueta"])


def tabla_f1_por_etiqueta(datos: dict, archivo: str) -> pd.DataFrame:
    """F1 por etiqueta de QuitoGeo para los modelos reentrenados, con el soporte (tokens oro)."""
    g_o = datos["mapeo"]["grupo_sin_etiqueta"]
    columnas, soporte = {}, {}
    for (herr, arch), regs in datos["preds"].items():
        if arch != archivo or datos["mapeo"]["herramientas"][herr.partition("_")[0]] != "quitogeo":
            continue
        tp, fp, fn = evaluar_fino(regs, g_o)
        etiquetas = set(tp) | set(fp) | set(fn)
        columnas[herr] = {e: prf(tp[e], fp[e], fn[e])[2] for e in etiquetas}
        for e in etiquetas:
            soporte[e] = tp[e] + fn[e]
    if not columnas:
        raise RuntimeError("No hay predicciones de modelos reentrenados (qg_*). Entrena y evalúa primero.")
    df = pd.DataFrame(columnas)
    df.insert(0, "tokens_oro", pd.Series(soporte))
    return df.sort_values("tokens_oro", ascending=False)
