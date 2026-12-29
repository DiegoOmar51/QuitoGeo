"""
QuitoGeo — Generador de direcciones sintéticas difíciles para Quito.

Genera direcciones "verdaderas" (canónicas) y las ensucia con ruido realista
(abreviaturas, typos, códigos deformados, referencias, WhatsApp, PII, etc.).
Cada registro guarda:
  - texto sucio (entrada del modelo)
  - tokens + etiquetas por token (para entrenar NER / deepparse)
  - dirección canónica estructurada + normalizada (respuesta correcta)
  - nivel de dificultad (1-5) y lista de ruidos aplicados

Todos los catálogos y probabilidades viven en config/*.json (nada quemado).

Uso:
  python generador.py --n 10000 --seed 42 --salida ../data
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import string
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

BASE = Path(__file__).parent


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
def cargar_json(nombre: str) -> dict:
    with open(BASE / "config" / nombre, encoding="utf-8") as f:
        return json.load(f)


def sin_tildes(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto)
    out = []
    for c in nfkd:
        if unicodedata.combining(c):
            continue
        out.append(c)
    # conservar la ñ si se quiere ruido parcial -> aquí también se elimina
    return "".join(out)


UNIDADES = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
            "diez", "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete",
            "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés",
            "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
DECENAS = {30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta", 70: "setenta",
           80: "ochenta", 90: "noventa"}
CENTENAS = {100: "ciento", 200: "doscientos", 300: "trescientos", 400: "cuatrocientos",
            500: "quinientos", 600: "seiscientos", 700: "setecientos", 800: "ochocientos",
            900: "novecientos"}


def numero_a_palabras(n: int) -> str:
    if n < 30:
        return UNIDADES[n]
    if n < 100:
        d, u = (n // 10) * 10, n % 10
        return DECENAS[d] if u == 0 else f"{DECENAS[d]} y {UNIDADES[u]}"
    if n == 100:
        return "cien"
    if n < 1000:
        c, r = (n // 100) * 100, n % 100
        return CENTENAS[c] if r == 0 else f"{CENTENAS[c]} {numero_a_palabras(r)}"
    return str(n)


EJE_PALABRAS = {
    "N": ["ene", "norte", "N"],
    "S": ["ese", "sur", "S"],
    "E": ["e", "este", "E"],
    "Oe": ["o e", "oeste", "OE", "O"],
}


# ----------------------------------------------------------------------------
# Modelo de datos
# ----------------------------------------------------------------------------
@dataclass
class Segmento:
    texto: str
    etiqueta: str  # "O" = relleno / conector


@dataclass
class Direccion:
    tipo: str
    segmentos: list[Segmento]
    canonico: dict
    ruidos: list[str] = field(default_factory=list)
    caso: str | None = None  # "lower" / "upper"


# ----------------------------------------------------------------------------
# Generador
# ----------------------------------------------------------------------------
class Generador:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.cat = cargar_json("catalogos.json")
        self.cfg = cargar_json("ruido.json")
        self.p = self.cfg["probabilidades"]
        self.olc = self.cfg["olc_alfabeto"]

    # ---------------- helpers aleatorios ----------------
    def ch(self, seq):
        return self.rng.choice(seq)

    def prob(self, p: float) -> bool:
        return self.rng.random() < p

    def elegir_ponderado(self, pesos: dict) -> str:
        claves = list(pesos.keys())
        return self.rng.choices(claves, weights=[pesos[k] for k in claves], k=1)[0]

    def metros(self) -> int:
        return self.rng.choice([self.rng.randint(1, 99), self.rng.randint(100, 250)]) \
            if self.prob(self.p["metros_largos"]) else self.rng.randint(2, 98)

    def zona(self) -> str:
        return "norte" if self.prob(self.p["zona_norte"]) else "sur"

    def sector(self, zona: str) -> str:
        return self.ch(self.cat[f"sectores_{zona}"])

    @staticmethod
    def separar_codigo(codigo: str) -> tuple[str, str]:
        for eje in ("Oe", "N", "S", "E"):
            if codigo.startswith(eje):
                return eje, codigo[len(eje):]
        return codigo, ""

    # ---------------- constructores de dirección canónica ----------------
    def par_calles(self, zona: str):
        ns = self.cat[f"calles_ns_{zona}"]
        eo = self.cat[f"calles_eo_{zona}"]
        a, b = self.ch(ns), self.ch(eo)
        # casa sobre calle N-S -> código de la transversal E-O
        if self.prob(self.p["par_calles_calle_ns"]) or a["codigo"] == "N-S":
            return a, b, b["codigo"]
        # casa sobre calle E-O -> código de la calle N-S que cruza
        return b, a, a["codigo"]

    def canon_base(self, tipo: str) -> dict:
        return {
            "tipo": tipo, "calle_principal": None, "codigo": None, "calle_secundaria": None,
            "calle_terciaria": None, "sector": None, "parroquia": None, "ciudad": "Quito",
            "conjunto": None, "edificio": None, "bloque": None, "piso": None, "unidad": None,
            "casa": None, "manzana": None, "lote": None, "via": None, "km": None,
            "numero_antiguo": None, "referencia": None, "notas": [], "telefono_presente": False,
            "url_mapa_presente": False, "plus_code_texto": None, "contradiccion": False,
            "sector_esperado": None,
        }

    def codigo_dict(self, cod_calle: str, m: int) -> dict:
        eje, ordinal = self.separar_codigo(cod_calle)
        return {"eje": eje, "ordinal": ordinal, "metros": m, "texto": f"{cod_calle}-{m}"}

    def gen_urbana_codigo(self) -> Direccion:
        z = self.zona()
        princ, sec, cod = self.par_calles(z)
        m = self.metros()
        c = self.canon_base("urbana_codigo")
        c.update(calle_principal=princ["nombre"], calle_secundaria=sec["nombre"],
                 codigo=self.codigo_dict(cod, m), sector=self.sector(z))
        segs = [Segmento(princ["nombre"], "CallePrincipal"),
                Segmento(c["codigo"]["texto"], "CodigoNomenclatura"),
                Segmento(self.ch(self.cfg["conectores_base"]), "O"),
                Segmento(sec["nombre"], "CalleSecundaria"),
                Segmento(c["sector"], "Sector"),
                Segmento(self.ch(self.cat["ciudad"]), "Ciudad")]
        if self.prob(self.p["casa_en_urbana"]):
            casa = f"Casa {self.rng.randint(1, 40)}"
            c["casa"] = casa
            segs.insert(4, Segmento(casa, "Casa"))
        d = Direccion("urbana_codigo", segs, c)
        d._meta = {"princ": princ, "sec": sec, "zona": z}
        return d

    def gen_urbana_entre(self) -> Direccion:
        z = self.zona()
        ns, eo = self.cat[f"calles_ns_{z}"], self.cat[f"calles_eo_{z}"]
        princ = self.ch(ns)
        b, t = self.rng.sample(eo, 2)
        m = self.metros()
        c = self.canon_base("urbana_entre_calles")
        c.update(calle_principal=princ["nombre"], calle_secundaria=b["nombre"],
                 calle_terciaria=t["nombre"], sector=self.sector(z))
        segs = [Segmento(princ["nombre"], "CallePrincipal")]
        if self.prob(self.p["codigo_en_entre_calles"]):
            c["codigo"] = self.codigo_dict(b["codigo"], m)
            segs.append(Segmento(c["codigo"]["texto"], "CodigoNomenclatura"))
        segs += [Segmento(self.ch(["entre", "entre la", "entre calles"]), "O"),
                 Segmento(b["nombre"], "CalleSecundaria"),
                 Segmento("y", "O"),
                 Segmento(t["nombre"], "CalleTerciaria"),
                 Segmento(c["sector"], "Sector")]
        d = Direccion("urbana_entre_calles", segs, c)
        d._meta = {"princ": princ, "sec": b, "zona": z}
        return d

    def gen_conjunto_edificio(self) -> Direccion:
        d = self.gen_urbana_codigo()
        d.tipo = d.canonico["tipo"] = "conjunto_edificio"
        c = d.canonico
        c["casa"] = None
        extra: list[Segmento] = []
        if self.prob(self.p["conjunto_vs_edificio"]):
            conj = self.ch(self.cat["conjuntos"])
            c["conjunto"] = conj
            extra.append(Segmento(conj, "Conjunto"))
            if self.prob(self.p["bloque_en_conjunto"]):
                c["bloque"] = f"Bloque {self.rng.randint(1, 12)}"
                extra.append(Segmento(c["bloque"], "Bloque"))
            c["casa"] = f"Casa {self.rng.randint(1, 120)}"
            extra.append(Segmento(c["casa"], "Casa"))
        else:
            ed = self.ch(self.cat["edificios"])
            c["edificio"] = ed
            piso = self.rng.randint(1, 18)
            c["piso"] = f"Piso {piso}"
            c["unidad"] = self.ch([f"Dpto. {piso}0{self.rng.randint(1, 6)}",
                                   f"Oficina {piso}0{self.rng.randint(1, 9)}",
                                   f"Departamento {piso}{self.rng.randint(1, 4)}"])
            extra += [Segmento(ed, "Edificio"), Segmento(c["piso"], "Piso"),
                      Segmento(c["unidad"], "Unidad")]
        # quitar la casa genérica si existía (texto y canónico)
        d.segmentos = [s for s in d.segmentos if s.etiqueta != "Casa"]
        idx = next(i for i, s in enumerate(d.segmentos) if s.etiqueta == "Sector")
        d.segmentos[idx:idx] = extra
        return d

    def gen_rural(self) -> Direccion:
        parr = self.ch(self.cat["parroquias_rurales"])
        barrio = self.ch(parr["barrios"])
        c = self.canon_base("rural_parroquia")
        c.update(parroquia=parr["nombre"], sector=barrio)
        segs: list[Segmento] = []
        if self.prob(self.p["rural_con_codigo"]):
            calle1, calle2 = self.rng.sample(self.cat["calles_repetidas_rurales"], 2)
            eje = self.ch(["N", "S", "E", "Oe"])
            cod = f"{eje}{self.rng.randint(1, 15)}"
            m = self.metros()
            c.update(calle_principal=calle1, calle_secundaria=calle2,
                     codigo=self.codigo_dict(cod, m))
            segs += [Segmento(calle1, "CallePrincipal"),
                     Segmento(c["codigo"]["texto"], "CodigoNomenclatura"),
                     Segmento("y", "O"), Segmento(calle2, "CalleSecundaria")]
        else:
            calle1 = self.ch(self.cat["calles_repetidas_rurales"])
            c["calle_principal"] = calle1
            c["manzana"] = f"Manzana {self.rng.randint(1, 40)}"
            c["lote"] = f"Lote {self.rng.randint(1, 60)}"
            segs += [Segmento(calle1, "CallePrincipal"),
                     Segmento(self.ch(["S/N", "s/n", "sin número"]), "O"),
                     Segmento(c["manzana"], "Manzana"), Segmento(c["lote"], "Lote")]
        segs += [Segmento(self.ch(["Barrio", "barrio", "sector", ""]) + f" {barrio}".rstrip(), "Sector"),
                 Segmento(self.ch(["Parroquia", "parroquia", ""]) + f" {parr['nombre']}", "Parroquia")]
        segs = [Segmento(s.texto.strip(), s.etiqueta) for s in segs]
        return Direccion("rural_parroquia", segs, c)

    def gen_via_km(self) -> Direccion:
        parr = self.ch(self.cat["parroquias_rurales"])
        via = self.ch(self.cat["vias_rurales"])
        km = self.rng.choice([self.rng.randint(1, 40), round(self.rng.uniform(1, 30), 1)])
        c = self.canon_base("via_kilometro")
        c.update(via=via, km=f"Km {km}", parroquia=parr["nombre"])
        segs = [Segmento(via, "Via"), Segmento(f"Km {km}", "Kilometro")]
        if self.prob(self.p["via_con_lote"]):
            c["lote"] = f"Lote {self.rng.randint(1, 80)}"
            segs.append(Segmento(c["lote"], "Lote"))
        if self.prob(self.p["via_con_sector"]):
            c["sector"] = self.ch(parr["barrios"])
            segs.append(Segmento(c["sector"], "Sector"))
        segs.append(Segmento(parr["nombre"], "Parroquia"))
        return Direccion("via_kilometro", segs, c)

    @staticmethod
    def contraer(rel: str, poi: str) -> tuple[str, str]:
        """'frente a' + 'el UPC' -> 'frente al' + 'UPC'; 'cerca de' + 'el parque' -> 'cerca del' + 'parque'."""
        if poi.startswith("el "):
            if rel.endswith(" a") or rel == "a":
                return rel + "l", poi[3:]
            if rel.endswith(" de") or rel == "de":
                return rel + "l", poi[3:]
        return rel, poi

    def referencia(self) -> tuple[list[Segmento], dict]:
        tipo = self.ch(list(self.cat["pois"].keys()))
        poi = self.ch(self.cat["pois"][tipo])
        rel = self.ch(self.cat["relaciones_referencia"])
        rel_txt, poi_txt = self.contraer(rel, poi)
        return ([Segmento(rel_txt, "RefRelacion"), Segmento(poi_txt, "RefPOI")],
                {"relacion": rel, "poi": poi, "tipo_poi": tipo, "texto": f"{rel_txt} {poi_txt}"})

    def nota(self) -> str:
        t = self.ch(self.cat["notas_acceso"])
        return t.format(n=self.rng.randint(1, 12), pisos=self.rng.randint(1, 4),
                        color=self.ch(self.cat["colores"]), lado=self.ch(self.cat["lados"]),
                        mano=self.ch(self.cat["manos"]))

    def gen_solo_referencia(self) -> Direccion:
        z = self.zona()
        c = self.canon_base("solo_referencia")
        refsegs, ref = self.referencia()
        c["referencia"] = ref
        c["sector"] = self.sector(z)
        n = self.nota()
        c["notas"].append(n)
        segs = refsegs + [Segmento(c["sector"], "Sector"), Segmento(n, "NotaAcceso")]
        if self.prob(self.p["referencia_con_calle"]):
            ns = self.ch(self.cat[f"calles_ns_{z}"])
            c["calle_principal"] = ns["nombre"]
            segs.insert(0, Segmento(self.ch(["por la", "en la", "sobre la"]), "O"))
            segs.insert(1, Segmento(self.ch(ns["alias"]), "CallePrincipal"))
        return Direccion("solo_referencia", segs, c)

    def gen_numeracion_antigua(self) -> Direccion:
        z = self.zona()
        princ, sec, _ = self.par_calles(z)
        num = str(self.rng.randint(100, 9999))
        c = self.canon_base("numeracion_antigua")
        c.update(calle_principal=princ["nombre"], calle_secundaria=sec["nombre"],
                 numero_antiguo=num, sector=self.sector(z))
        segs = [Segmento(princ["nombre"], "CallePrincipal"),
                Segmento(self.ch(["", "No.", "#", "Nro."]), "O"),
                Segmento(num, "NumeroAntiguo"),
                Segmento("y", "O"), Segmento(sec["nombre"], "CalleSecundaria"),
                Segmento(c["sector"], "Sector")]
        segs = [s for s in segs if s.texto]
        return Direccion("numeracion_antigua", segs, c)

    def gen_calle_solo_codigo(self) -> Direccion:
        z = self.zona()
        eje1 = self.ch(["E", "Oe"])
        eje2 = "N" if z == "norte" else "S"
        cod1 = f"{eje1}{self.rng.randint(1, 15)}{self.ch(['', '', 'A', 'B', 'C', 'D'])}"
        cod2 = f"{eje2}{self.rng.randint(10, 90)}{self.ch(['', '', 'A', 'B'])}"
        m = self.metros()
        c = self.canon_base("calle_solo_codigo")
        c.update(calle_principal=f"Calle {cod1}", calle_secundaria=f"Calle {cod2}",
                 codigo=self.codigo_dict(cod2, m), sector=self.sector(z))
        segs = [Segmento(f"Calle {cod1}", "CallePrincipal"),
                Segmento(c["codigo"]["texto"], "CodigoNomenclatura"),
                Segmento("y", "O"), Segmento(f"Calle {cod2}", "CalleSecundaria"),
                Segmento(c["sector"], "Sector")]
        return Direccion("calle_solo_codigo", segs, c)

    # ---------------- ruido ----------------
    def r_abreviar(self, d: Direccion):
        ab = self.cfg["abreviaturas"]
        for s in d.segmentos:
            if s.etiqueta == "O":
                continue
            palabras = s.texto.split(" ")
            for i, p in enumerate(palabras):
                if p in ab and self.prob(self.p["abreviar_palabra"]):
                    palabras[i] = self.ch(ab[p])
            s.texto = " ".join(palabras)

    def r_typo(self, d: Direccion):
        cand = [s for s in d.segmentos if s.etiqueta in
                ("CallePrincipal", "CalleSecundaria", "Sector", "Parroquia", "RefPOI", "Conjunto",
                 "Edificio", "Via", "CalleTerciaria")]
        if not cand:
            return
        s = self.ch(cand)
        palabras = s.texto.split(" ")
        idxs = [i for i, p in enumerate(palabras) if len(p) > 3]
        if not idxs:
            return
        i = self.ch(idxs)
        w = list(palabras[i])
        op = self.ch(["swap", "drop", "dup", "vecino", "b_v", "s_z", "ll_y"])
        j = self.rng.randint(1, len(w) - 2)
        if op == "swap":
            w[j], w[j + 1] = w[j + 1], w[j]
        elif op == "drop":
            del w[j]
        elif op == "dup":
            w.insert(j, w[j])
        elif op == "vecino":
            vec = self.cfg["teclado_vecinos"]
            if w[j].lower() in vec:
                w[j] = self.ch(vec[w[j].lower()])
        palabra = "".join(w)
        if op == "b_v":
            palabra = palabra.replace("v", "b") if "v" in palabra else palabra.replace("b", "v")
        elif op == "s_z":
            palabra = palabra.replace("s", "z", 1) if "s" in palabra else palabra.replace("c", "s", 1)
        elif op == "ll_y":
            palabra = palabra.replace("ll", "y") if "ll" in palabra else palabra.replace("y", "ll", 1)
        palabras[i] = palabra
        s.texto = " ".join(palabras)

    def _seg_codigo(self, d: Direccion):
        return next((s for s in d.segmentos if s.etiqueta == "CodigoNomenclatura"), None)

    def r_codigo_deformado(self, d: Direccion):
        s, c = self._seg_codigo(d), d.canonico.get("codigo")
        if not s or not c:
            return
        e, o, m = c["eje"], c["ordinal"], c["metros"]
        e_var = self.cfg["codigo_eje_variantes"].get(e, [e])
        ev = self.ch(e_var)
        s.texto = self.ch(self.cfg["codigo_formatos"]).format(ev=ev, o=o, m=m)

    def r_codigo_en_palabras(self, d: Direccion):
        s, c = self._seg_codigo(d), d.canonico.get("codigo")
        if not s or not c or not c["ordinal"].isdigit():
            return
        e = self.ch(EJE_PALABRAS.get(c["eje"], [c["eje"]]))
        o = numero_a_palabras(int(c["ordinal"])) if self.prob(self.p["codigo_ordinal_en_palabras"]) else c["ordinal"]
        m = numero_a_palabras(c["metros"]) if self.prob(self.p["codigo_metros_en_palabras"]) else str(c["metros"])
        s.texto = f"{e} {o} {self.ch(['guion', 'raya', 'menos', '-'])} {m}"

    def r_quitar_eje_codigo(self, d: Direccion):
        s, c = self._seg_codigo(d), d.canonico.get("codigo")
        if s and c:
            s.texto = self.ch([f"{c['ordinal']}-{c['metros']}", f"No. {c['ordinal']}-{c['metros']}",
                               f"#{c['ordinal']}-{c['metros']}", f"Nro {c['ordinal']}-{c['metros']}"])

    def r_usar_alias(self, d: Direccion):
        meta = getattr(d, "_meta", None)
        if not meta:
            return
        for s in d.segmentos:
            if s.etiqueta == "CallePrincipal" and self.prob(self.p["alias_calle"]):
                s.texto = self.ch(meta["princ"]["alias"])
            elif s.etiqueta == "CalleSecundaria" and self.prob(self.p["alias_calle"]):
                s.texto = self.ch(meta["sec"]["alias"])

    def r_reordenar(self, d: Direccion):
        mover = [s for s in d.segmentos if s.etiqueta in ("Sector", "Parroquia", "RefRelacion", "RefPOI",
                                                            "Conjunto", "Edificio", "NotaAcceso")]
        if not mover:
            return
        modo = self.ch(["sector_inicio", "rotar", "conjunto_inicio"])
        if modo == "sector_inicio":
            s = self.ch(mover)
            d.segmentos.remove(s)
            d.segmentos.insert(0, s)
        elif modo == "rotar" and len(d.segmentos) > 3:
            k = self.rng.randint(1, len(d.segmentos) - 2)
            d.segmentos = d.segmentos[k:] + d.segmentos[:k]
        else:
            bloque = [s for s in d.segmentos if s.etiqueta in ("Conjunto", "Edificio", "Bloque", "Casa",
                                                               "Piso", "Unidad")]
            if bloque:
                resto = [s for s in d.segmentos if s not in bloque]
                d.segmentos = bloque + resto

    def r_relleno_whatsapp(self, d: Direccion):
        if self.prob(self.p["relleno_inicio"]):
            d.segmentos.insert(0, Segmento(self.ch(self.cfg["rellenos_inicio"]), "O"))
        if self.prob(self.p["relleno_fin"]):
            d.segmentos.append(Segmento(self.ch(self.cfg["rellenos_fin"]), "O"))

    def r_agregar_referencia(self, d: Direccion):
        if d.canonico["referencia"]:
            return
        segs, ref = self.referencia()
        d.canonico["referencia"] = ref
        pos = self.ch([0, len(d.segmentos)]) if self.prob(self.p["referencia_al_inicio"]) else len(d.segmentos)
        d.segmentos[pos:pos] = segs

    def r_agregar_nota(self, d: Direccion):
        n = self.nota()
        d.canonico["notas"].append(n)
        d.segmentos.append(Segmento(n, "NotaAcceso"))

    def r_agregar_telefono(self, d: Direccion):
        # Números claramente ficticios (rango 0900000xxx) — sirven para entrenar el borrado de PII
        tel = f"0900000{self.rng.randint(100, 999)}"
        tel = self.ch([tel, f"{tel[:3]} {tel[3:6]} {tel[6:]}", f"+593{tel[1:]}"])
        d.canonico["telefono_presente"] = True
        d.segmentos.append(Segmento(self.ch(["cel", "llamar al", "tel:", "whatsapp", "cel."]), "O"))
        d.segmentos.append(Segmento(tel, "Telefono"))

    def r_agregar_url_mapa(self, d: Direccion):
        code = "".join(self.rng.choice(string.ascii_letters + string.digits) for _ in range(14))
        d.canonico["url_mapa_presente"] = True
        d.segmentos.append(Segmento(self.ch(["ubicación:", "mapa:", "aquí la ubicación"]), "O"))
        d.segmentos.append(Segmento(f"https://maps.app.goo.gl/{code}", "UrlMapa"))

    def r_agregar_plus_code(self, d: Direccion):
        pc = "".join(self.ch(self.olc) for _ in range(4)) + "+" + "".join(self.ch(self.olc) for _ in range(2))
        d.canonico["plus_code_texto"] = pc
        d.segmentos.append(Segmento(pc, "PlusCode"))

    def r_quitar_conector(self, d: Direccion):
        d.segmentos = [s for s in d.segmentos if not (s.etiqueta == "O" and s.texto in
                                                      self.cfg["conectores"] and self.prob(self.p["quitar_conector"]))]

    def r_sector_contradictorio(self, d: Direccion):
        s = next((x for x in d.segmentos if x.etiqueta == "Sector"), None)
        meta = getattr(d, "_meta", None)
        if not s or not meta:
            return
        otra = "sur" if meta["zona"] == "norte" else "norte"
        d.canonico["sector_esperado"] = d.canonico["sector"]
        d.canonico["sector"] = self.sector(otra)
        d.canonico["contradiccion"] = True
        s.texto = d.canonico["sector"]

    def r_duplicar_info(self, d: Direccion):
        cand = [s for s in d.segmentos if s.etiqueta in ("Sector", "CallePrincipal", "Ciudad", "Parroquia")]
        if cand:
            s = self.ch(cand)
            d.segmentos.append(Segmento(s.texto, s.etiqueta))

    def r_abreviaturas_chat(self, d: Direccion):
        chat = self.cfg["chat"]
        for s in d.segmentos:
            for k, v in chat.items():
                if f" {k} " in f" {s.texto} " and self.prob(self.p["abreviatura_chat"]):
                    s.texto = f" {s.texto} ".replace(f" {k} ", f" {v} ").strip()

    def r_emojis(self, d: Direccion):
        for _ in range(self.rng.randint(1, 3)):
            pos = self.rng.randint(0, len(d.segmentos))
            d.segmentos.insert(pos, Segmento(self.ch(self.cfg["emojis"]), "O"))

    def r_quitar_espacios(self, d: Direccion):
        cand = [s for s in d.segmentos if " " in s.texto and s.etiqueta != "O"]
        if cand:
            s = self.ch(cand)
            s.texto = s.texto.replace(". ", ".", 1) if ". " in s.texto else s.texto.replace(" ", "", 1)

    def r_quitar_ciudad(self, d: Direccion):
        d.segmentos = [s for s in d.segmentos if s.etiqueta != "Ciudad"]

    @staticmethod
    def _estado(d: Direccion):
        return (json.dumps(d.canonico, sort_keys=True, ensure_ascii=False),
                tuple((s.texto, s.etiqueta) for s in d.segmentos))

    RUIDO_GLOBAL = {"quitar_tildes", "minusculas", "mayusculas", "puntuacion_caotica"}

    def aplicar_ruido(self, d: Direccion, nivel: int):
        rango = self.cfg["ruidos_por_nivel"][str(nivel)]
        k = self.rng.randint(rango["min"], rango["max"])
        pesos = dict(self.cfg["pesos_ruido"])
        elegidos = []
        for _ in range(k):
            if not pesos:
                break
            r = self.elegir_ponderado(pesos)
            pesos.pop(r)
            if r == "minusculas":
                pesos.pop("mayusculas", None)
            if r == "mayusculas":
                pesos.pop("minusculas", None)
            elegidos.append(r)
        # orden: estructurales primero, cosméticos al final
        orden = ["sector_contradictorio", "usar_alias", "agregar_referencia", "agregar_nota",
                 "agregar_telefono", "agregar_url_mapa", "agregar_plus_code", "duplicar_info",
                 "codigo_deformado", "codigo_en_palabras", "quitar_eje_codigo", "quitar_conector",
                 "quitar_ciudad", "reordenar", "relleno_whatsapp", "emojis", "abreviar",
                 "abreviaturas_chat", "typo", "quitar_espacios"]
        aplicados = {r for r in elegidos if r in self.RUIDO_GLOBAL}
        for r in sorted(elegidos, key=lambda x: orden.index(x) if x in orden else 99):
            if r in self.RUIDO_GLOBAL:
                continue
            antes = self._estado(d)
            getattr(self, f"r_{r}")(d)
            if self._estado(d) != antes:
                aplicados.add(r)
        # solo se registran los ruidos que realmente cambiaron algo
        d.ruidos = [r for r in elegidos if r in aplicados]

    # ---------------- ensamblado ----------------
    PEGADOS = {("CallePrincipal", "CodigoNomenclatura"), ("CallePrincipal", "NumeroAntiguo"),
               ("RefRelacion", "RefPOI"), ("Via", "Kilometro"), ("Conjunto", "Bloque"),
               ("Manzana", "Lote"), ("Edificio", "Piso"), ("Piso", "Unidad")}

    def separadores_para(self, prev: Segmento | None, cur: Segmento, caotico: bool) -> list[str]:
        if caotico:
            return self.cfg["separadores"]
        if prev is None:
            return [" "]
        if (prev.etiqueta, cur.etiqueta) in self.PEGADOS or prev.etiqueta == "O" or cur.etiqueta == "O":
            return [" "]
        return [", ", ", ", ", ", " "]

    def ensamblar(self, d: Direccion) -> tuple[str, list[str], list[str]]:
        caotico = "puntuacion_caotica" in d.ruidos
        texto, tokens, tags = "", [], []
        prev: Segmento | None = None
        for i, s in enumerate(d.segmentos):
            t = s.texto.strip()
            if not t:
                continue
            seps = self.separadores_para(prev, s, caotico)
            prev = s
            if "quitar_tildes" in d.ruidos:
                t = sin_tildes(t)
            if "minusculas" in d.ruidos:
                t = t.lower()
            elif "mayusculas" in d.ruidos:
                t = t.upper()
            partes = t.split()
            if tokens:
                sep = self.ch(seps)
                if sep.strip() and not sep[0].isspace():
                    # puntuación pegada al token anterior
                    tokens[-1] += sep.strip()
                    texto += sep.strip()
                    texto += " " if not sep.endswith("\n") else "\n"
                elif sep.strip():
                    # separador suelto (" - ", " / ", " | ") -> token propio con etiqueta O
                    texto += " " + sep.strip() + " "
                    tokens.append(sep.strip())
                    tags.append("O")
                else:
                    texto += "\n" if "\n" in sep else " "
            for j, p in enumerate(partes):
                if j > 0:
                    texto += " "
                texto += p
                tokens.append(p)
                tags.append(s.etiqueta)
        if caotico and self.prob(self.p["puntuacion_final_caotica"]):
            extra = self.ch(["..", "!!", "...", " ."])
            tokens[-1] += extra.strip()
            texto += extra.strip()
        return texto.strip(), tokens, tags

    # ---------------- normalización canónica ----------------
    @staticmethod
    def normalizar(c: dict) -> str:
        partes = []
        if c["via"]:
            partes.append(f"{c['via']} {c['km']}")
        if c["calle_principal"]:
            p = c["calle_principal"]
            if c["codigo"]:
                p += f" {c['codigo']['texto']}"
            if c["numero_antiguo"]:
                p += f" {c['numero_antiguo']}"
            if c["calle_terciaria"]:
                p += f" entre {c['calle_secundaria']} y {c['calle_terciaria']}"
            elif c["calle_secundaria"]:
                p += f" y {c['calle_secundaria']}"
            partes.append(p)
        if c["referencia"] and not c["calle_principal"] and not c["via"]:
            partes.append(c["referencia"]["texto"])
        for k in ("conjunto", "edificio", "bloque", "casa", "piso", "unidad", "manzana", "lote"):
            if c[k]:
                partes.append(c[k])
        if c["sector"]:
            partes.append(c["sector"])
        if c["parroquia"]:
            partes.append(f"Parroquia {c['parroquia']}")
        partes.append("Quito")
        return ", ".join(partes)

    # ---------------- registro ----------------
    def generar_uno(self, idx: int) -> dict:
        tipo = self.elegir_ponderado(self.cfg["tipos_direccion"])
        d = {
            "urbana_codigo": self.gen_urbana_codigo,
            "urbana_entre_calles": self.gen_urbana_entre,
            "conjunto_edificio": self.gen_conjunto_edificio,
            "rural_parroquia": self.gen_rural,
            "via_kilometro": self.gen_via_km,
            "solo_referencia": self.gen_solo_referencia,
            "numeracion_antigua": self.gen_numeracion_antigua,
            "calle_solo_codigo": self.gen_calle_solo_codigo,
        }[tipo]()
        nivel = int(self.elegir_ponderado(self.cfg["distribucion_dificultad"]))
        nivel = max(nivel, self.cfg["min_nivel_tipo"].get(tipo, 1))
        self.aplicar_ruido(d, nivel)
        texto, tokens, tags = self.ensamblar(d)
        return {
            "id": f"QG-{idx:06d}",
            "texto": texto,
            "dificultad": nivel,
            "tipo": d.tipo,
            "ruidos": d.ruidos,
            "tokens": tokens,
            "etiquetas": tags,
            "canonico": d.canonico,
            "direccion_normalizada": self.normalizar(d.canonico),
            "codigo_sintetico": True,
        }


# ----------------------------------------------------------------------------
# Salidas
# ----------------------------------------------------------------------------
def escribir(registros: list[dict], salida: Path, seed: int, particion: dict):
    salida.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    rng.shuffle(registros)
    n = len(registros)
    fin_train = int(n * particion["train"])
    fin_val = int(n * (particion["train"] + particion["val"]))
    cortes = {"train": registros[:fin_train],
              "val": registros[fin_train:fin_val],
              "test": registros[fin_val:]}
    cortes["test_dificil"] = [r for r in cortes["test"] if r["dificultad"] == 5]

    for nombre, regs in cortes.items():
        with open(salida / f"{nombre}.jsonl", "w", encoding="utf-8") as f:
            for r in regs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        # formato deepparse: columnas Address, Tags
        with open(salida / f"{nombre}_deepparse.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Address", "Tags"])
            for r in regs:
                w.writerow([" ".join(r["tokens"]), json.dumps(r["etiquetas"], ensure_ascii=False)])

    # CSV plano para revisar en Excel
    with open(salida / "direcciones_sinteticas.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "dificultad", "tipo", "texto", "direccion_normalizada", "ruidos",
                    "contradiccion", "telefono_presente"])
        for r in registros:
            w.writerow([r["id"], r["dificultad"], r["tipo"], r["texto"], r["direccion_normalizada"],
                        "|".join(r["ruidos"]), r["canonico"]["contradiccion"],
                        r["canonico"]["telefono_presente"]])
    return {k: len(v) for k, v in cortes.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--salida", type=str, default=None,
                    help="Carpeta de salida (relativa a synth/ o absoluta). Por defecto: salida_defecto de ruido.json")
    a = ap.parse_args()
    g = Generador(a.seed)
    regs = [g.generar_uno(i) for i in range(a.n)]
    salida = BASE / (a.salida or g.cfg["salida_defecto"])
    tamanos = escribir(regs, salida, a.seed, g.cfg["particion"])
    print(json.dumps(tamanos, indent=2))


if __name__ == "__main__":
    main()
