#!/usr/bin/env python3
"""
PROYECTO APD · Apartado 5 · Enriquecimiento semántico con Wikidata (Nico)

Enlaza los municipios y operadores del almacén con sus entidades de Wikidata y genera
las relaciones schema:sameAs.

  1. Municipios: consulta SPARQL por código INE (P772) y comprobación contra el GeoJSON
     del proyecto (los 141 códigos) y contra la población de las fichas DGT 2025.
  2. Operadores: verifica en Wikidata los QID revisados a mano en operadores_revision.csv
     (solo se enlazan los de confianza "alta") y guarda las búsquedas como evidencia.
  3. Genera enlaces_sameas.ttl y enlaces_sameas.jsonld con RDFLib y los comprueba con una
     consulta SPARQL local.

Uso (desde la carpeta raíz del proyecto, C:\\APD):
    python semantica/wikidata/enriquecer_wikidata.py            # consulta Wikidata (necesita internet)
    python semantica/wikidata/enriquecer_wikidata.py --sin-red  # usa la caché de resultados/

Requisitos: pip install rdflib requests
"""
import argparse
import csv
import difflib
import json
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD

# --------------------------------------------------------------------------------------
# Configuración común con el resto del apartado 5 (acordar con Oussama y Adrián)
# --------------------------------------------------------------------------------------
BASE_URI = "http://apd.ua.es/recarga/"           # espacio de nombres del proyecto
URI_MUNICIPIO = BASE_URI + "municipio/{cod_ine}"  # p. ej. .../municipio/03014
URI_OPERADOR = BASE_URI + "operador/{id_ocm}"     # p. ej. .../operador/3324
SCHEMA = Namespace("https://schema.org/")
CLASE_MUNICIPIO = SCHEMA.City                     # o SCHEMA.AdministrativeArea si se acuerda
CLASE_OPERADOR = SCHEMA.Organization
WD = Namespace("http://www.wikidata.org/entity/")

ENDPOINT = "https://query.wikidata.org/sparql"
API = "https://www.wikidata.org/w/api.php"
USER_AGENT = "APD-UA-recarga/1.0 (proyecto universitario, Universidad de Alicante)"
UMBRAL_NOMBRE = 0.85        # similitud mínima entre el nombre del proyecto y el de Wikidata
UMBRAL_POBLACION = 5.0      # % de diferencia de población a partir del que se avisa

AQUI = Path(__file__).resolve().parent
CONSULTAS = AQUI / "consultas"
RESULTADOS = AQUI / "resultados"
EVIDENCIAS = RESULTADOS / "evidencias"


# --------------------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------------------
class Registro:
    """Escribe en pantalla y en el fichero de log de evidencias."""
    def __init__(self, ruta):
        self.f = open(ruta, "w", encoding="utf-8")

    def __call__(self, *txt):
        linea = " ".join(str(t) for t in txt)
        print(linea)
        self.f.write(linea + "\n")
        self.f.flush()


def normalizar(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"\b(el|la|los|las|l|els|les)\b", " ", s.replace("'", " "))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def similitud(nombre_proyecto, etiquetas):
    """Mejor similitud entre las partes de un nombre bilingüe ("Alicante/Alacant") y las etiquetas."""
    partes = [p for p in nombre_proyecto.split("/") if p.strip()]
    cand = [e for e in etiquetas if e]
    if not cand:
        return 0.0
    return max(difflib.SequenceMatcher(None, normalizar(p), normalizar(e)).ratio() for p in partes for e in cand)


def leer_consulta(nombre, valores=None):
    q = (CONSULTAS / nombre).read_text(encoding="utf-8")
    if valores is not None:
        q = q.replace("{VALORES}", " ".join(f"wd:{v}" for v in valores))
    return q


def sparql(q):
    import requests
    for intento in (1, 2):
        r = requests.get(ENDPOINT, params={"query": q, "format": "json"},
                         headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"}, timeout=90)
        if r.status_code == 200:
            return r.json()
        if intento == 1:
            time.sleep(5)
    r.raise_for_status()


def buscar_entidades(texto, idioma="es"):
    import requests
    r = requests.get(API, params={"action": "wbsearchentities", "format": "json", "type": "item", "limit": 5,
                                  "language": idioma, "uselang": idioma, "search": texto},
                     headers={"User-Agent": USER_AGENT}, timeout=30)
    r.raise_for_status()
    return [{"qid": s["id"], "etiqueta": s.get("label", ""), "descripcion": s.get("description", "")}
            for s in r.json().get("search", [])]


def valor(b, k):
    return b[k]["value"] if k in b else ""


def qid(uri):
    return uri.rsplit("/", 1)[-1]


def escribir_csv(ruta, filas, campos):
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        w.writeheader()
        w.writerows(filas)


# --------------------------------------------------------------------------------------
# 1 · Municipios
# --------------------------------------------------------------------------------------
def municipios(raiz, con_red, log):
    log("\n== 1 · Municipios ==")
    if con_red:
        res = sparql(leer_consulta("01_municipios_por_codigo_ine.rq"))
        (EVIDENCIAS / "01_municipios_respuesta.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        wd = [{"cod_ine": valor(b, "ine"), "qid": qid(valor(b, "municipio")),
               "etiqueta_es": valor(b, "etiqueta_es"), "etiqueta_ca": valor(b, "etiqueta_ca")}
              for b in res["results"]["bindings"]]
        json.dump({"fuente": ENDPOINT + " (consulta 01)", "fecha_consulta": datetime.now().strftime("%Y-%m-%d"), "filas": wd},
                  open(RESULTADOS / "cache_municipios_wikidata.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        sin_tipo = sparql(leer_consulta("03_municipios_sin_tipo_municipio.rq"))
        (EVIDENCIAS / "03_municipios_sin_tipo_respuesta.json").write_text(json.dumps(sin_tipo, ensure_ascii=False, indent=1), encoding="utf-8")
        log("Municipios con código INE pero sin P31 = municipio de España:",
            ", ".join(f"{valor(b, 'ine')} {valor(b, 'etiqueta')} ({qid(valor(b, 'municipio'))})" for b in sin_tipo["results"]["bindings"]))
    else:
        cache = json.load(open(RESULTADOS / "cache_municipios_wikidata.json", encoding="utf-8"))
        wd = cache["filas"]
        log(f"Sin red: uso la caché del {cache['fecha_consulta']}")

    por_ine = {}
    for m in wd:
        por_ine.setdefault(m["cod_ine"], []).append(m)
    duplicados = {k: v for k, v in por_ine.items() if len(v) > 1}

    geo = json.load(open(raiz / "datos/origen/geografia/municipios_alicante.geojson", encoding="utf-8"))
    proyecto = {f["properties"]["cod_ine"]: f["properties"]["municipio"] for f in geo["features"]}

    filas = []
    for ine in sorted(proyecto):
        nombre = proyecto[ine]
        cands = por_ine.get(ine, [])
        if not cands:
            filas.append({"cod_ine": ine, "nombre_proyecto": nombre, "qid": "", "uri_wikidata": "", "etiqueta_es": "",
                          "etiqueta_ca": "", "similitud_nombre": "", "estado": "SIN_ENTIDAD"})
            continue
        m = cands[0]
        s = similitud(nombre, [m["etiqueta_es"], m["etiqueta_ca"]])
        estado = "DUPLICADO" if len(cands) > 1 else ("OK" if s >= UMBRAL_NOMBRE else "REVISAR_NOMBRE")
        filas.append({"cod_ine": ine, "nombre_proyecto": nombre, "qid": m["qid"], "uri_wikidata": str(WD[m["qid"]]),
                      "etiqueta_es": m["etiqueta_es"], "etiqueta_ca": m["etiqueta_ca"],
                      "similitud_nombre": f"{s:.2f}", "estado": estado})

    escribir_csv(RESULTADOS / "municipios_wikidata.csv", filas,
                 ["cod_ine", "nombre_proyecto", "qid", "uri_wikidata", "etiqueta_es", "etiqueta_ca", "similitud_nombre", "estado"])
    solo_wd = sorted(set(por_ine) - set(proyecto))
    log(f"Municipios del proyecto: {len(proyecto)} | entidades Wikidata con código 03xxx: {len(por_ine)}")
    log(f"Enlazados OK: {sum(f['estado'] == 'OK' for f in filas)} | revisar nombre: "
        f"{sum(f['estado'] == 'REVISAR_NOMBRE' for f in filas)} | sin entidad: {sum(f['estado'] == 'SIN_ENTIDAD' for f in filas)} | "
        f"código INE con varias entidades: {len(duplicados)} | códigos solo en Wikidata: {solo_wd or 'ninguno'}")
    for f in filas:
        if f["estado"] != "OK":
            log("  REVISAR:", f)
    return filas


def comprobar_poblacion(raiz, filas_mun, con_red, log):
    log("\n== 1b · Control de coincidencias: población Wikidata frente a fichas DGT 2025 ==")
    if not con_red:
        log("Sin red: se omite (los resultados de la última ejecución están en comprobacion_poblacion.csv)")
        return
    qids = [f["qid"] for f in filas_mun if f["qid"]]
    res = sparql(leer_consulta("04_poblacion_wikidata_municipios.rq", qids))
    (EVIDENCIAS / "04_poblacion_respuesta.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    wd = {valor(b, "ine"): (valor(b, "poblacion"), valor(b, "fecha_poblacion")[:10], valor(b, "superficie_km2"))
          for b in res["results"]["bindings"]}
    dgt = {}
    with open(raiz / "datos/intermedios/dgt/fact_parque_municipio.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            if r["anio"] == "2025" and r["poblacion_total"]:
                dgt[r["cod_ine_norm"]] = int(r["poblacion_total"])
    filas, difs = [], []
    for f in filas_mun:
        p, fecha, sup = wd.get(f["cod_ine"], ("", "", ""))
        d = dgt.get(f["cod_ine"])
        pct = (100 * (int(float(p)) - d) / d) if p and d else None
        if pct is not None:
            difs.append(abs(pct))
        filas.append({"cod_ine": f["cod_ine"], "nombre_proyecto": f["nombre_proyecto"], "qid": f["qid"],
                      "poblacion_wikidata": int(float(p)) if p else "", "fecha_wikidata": fecha, "poblacion_dgt_2025": d or "",
                      "diferencia_pct": f"{pct:.2f}" if pct is not None else "", "superficie_km2_wikidata": sup,
                      "estado": "" if pct is None else ("OK" if abs(pct) <= UMBRAL_POBLACION else "AVISO")})
    escribir_csv(RESULTADOS / "comprobacion_poblacion.csv", filas, list(filas[0].keys()))
    difs.sort()
    if difs:
        log(f"Municipios comparados: {len(difs)} | mediana |dif| = {difs[len(difs) // 2]:.2f} % | "
            f"con |dif| > {UMBRAL_POBLACION} %: {sum(d > UMBRAL_POBLACION for d in difs)}")
    for f in filas:
        if f["estado"] == "AVISO":
            log("  AVISO población:", f["cod_ine"], f["nombre_proyecto"], f["poblacion_wikidata"], "vs", f["poblacion_dgt_2025"])


# --------------------------------------------------------------------------------------
# 2 · Operadores
# --------------------------------------------------------------------------------------
def operadores(con_red, log):
    log("\n== 2 · Operadores ==")
    with open(AQUI / "operadores_revision.csv", encoding="utf-8") as f:
        revision = list(csv.DictReader(f, delimiter=";"))
    qids = sorted({q for r in revision for q in r["qid"].split()})

    if con_red:
        res = sparql(leer_consulta("02_verificar_entidades.rq", qids))
        (EVIDENCIAS / "02_operadores_respuesta.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        info = {qid(valor(b, "entidad")): {"etiqueta": valor(b, "etiqueta"), "descripcion": valor(b, "descripcion"),
                                            "tipos": valor(b, "tipos"), "paises": valor(b, "paises"), "web": valor(b, "sitio_web")}
                for b in res["results"]["bindings"]}
        busquedas = {}
        for r in revision:
            termino = re.sub(r"\((ES|Es|DE|Spain)\)|\bBV\b|\bGmbH\b", "", r["nombre_ocm"]).strip(" -|")
            try:
                busquedas[r["id_ocm"]] = {"termino": termino, "candidatos": buscar_entidades(termino)}
            except Exception as e:  # la búsqueda es solo evidencia: no para el proceso
                busquedas[r["id_ocm"]] = {"termino": termino, "error": str(e)}
            time.sleep(0.3)
        (EVIDENCIAS / "busqueda_operadores.json").write_text(json.dumps(busquedas, ensure_ascii=False, indent=1), encoding="utf-8")
        json.dump({"fuente": ENDPOINT + " (consulta 02)", "fecha_consulta": datetime.now().strftime("%Y-%m-%d"),
                   "entidades": {k: {"etiqueta": v["etiqueta"], "descripcion": v["descripcion"]} for k, v in info.items()}},
                  open(RESULTADOS / "cache_operadores_wikidata.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        cache = json.load(open(RESULTADOS / "cache_operadores_wikidata.json", encoding="utf-8"))
        info = cache["entidades"]
        log(f"Sin red: uso la caché del {cache['fecha_consulta']}")

    no_existen = [q for q in qids if q not in info]
    filas = []
    for r in revision:
        qs = r["qid"].split()
        et = " / ".join(info.get(q, {}).get("etiqueta", "¿no existe?") for q in qs)
        enlazar = r["enlazar"] == "S" and len(qs) == 1 and qs[0] in info
        filas.append({"id_ocm": r["id_ocm"], "nombre_ocm": r["nombre_ocm"], "qid": r["qid"],
                      "uri_wikidata": str(WD[qs[0]]) if enlazar else "", "etiqueta_wikidata": et if qs else "",
                      "confianza": r["confianza"], "enlazado": "S" if enlazar else "N", "motivo": r["motivo"]})
    escribir_csv(RESULTADOS / "operadores_wikidata.csv", filas,
                 ["id_ocm", "nombre_ocm", "qid", "uri_wikidata", "etiqueta_wikidata", "confianza", "enlazado", "motivo"])
    cuenta = {c: sum(f["confianza"] == c for f in filas) for c in ("alta", "media", "ninguna", "no_aplica")}
    log(f"Operadores: {len(filas)} | confianza {cuenta} | enlazados con sameAs: {sum(f['enlazado'] == 'S' for f in filas)}")
    log(f"QID revisados que no existen en Wikidata: {no_existen or 'ninguno'}")
    return filas


# --------------------------------------------------------------------------------------
# 3 · RDF
# --------------------------------------------------------------------------------------
def generar_rdf(filas_mun, filas_op, log):
    log("\n== 3 · Tripletas schema:sameAs ==")
    g = Graph()
    g.bind("schema", SCHEMA)
    g.bind("wd", WD)
    g.bind("mun", Namespace(URI_MUNICIPIO.split("{")[0]))
    g.bind("op", Namespace(URI_OPERADOR.split("{")[0]))
    for f in filas_mun:
        if f["estado"] != "OK":
            continue
        s = URIRef(URI_MUNICIPIO.format(cod_ine=f["cod_ine"]))
        g.add((s, RDF.type, CLASE_MUNICIPIO))
        g.add((s, SCHEMA.identifier, Literal(f["cod_ine"])))
        g.add((s, SCHEMA.sameAs, WD[f["qid"]]))
    for f in filas_op:
        if f["enlazado"] != "S":
            continue
        s = URIRef(URI_OPERADOR.format(id_ocm=f["id_ocm"]))
        g.add((s, RDF.type, CLASE_OPERADOR))
        g.add((s, SCHEMA.identifier, Literal(f["id_ocm"])))
        g.add((s, SCHEMA.sameAs, WD[f["qid"]]))

    ttl = RESULTADOS / "enlaces_sameas.ttl"
    g.serialize(ttl, format="turtle", encoding="utf-8")
    contexto = {"schema": str(SCHEMA), "wd": str(WD)}
    (RESULTADOS / "enlaces_sameas.jsonld").write_text(g.serialize(format="json-ld", context=contexto, indent=1), encoding="utf-8")
    log(f"Tripletas: {len(g)} | ficheros: {ttl.name}, enlaces_sameas.jsonld")

    # Comprobación: se vuelve a leer el Turtle y se lanza la consulta local 05
    g2 = Graph().parse(ttl, format="turtle")
    for fila in g2.query((CONSULTAS / "05_consulta_local_sameas.rq").read_text(encoding="utf-8")):
        log(f"  {fila.clase}: {fila.enlazados} recursos con schema:sameAs")
    return len(g)


# --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sin-red", action="store_true", help="no consulta Wikidata: usa la caché guardada en resultados/")
    ap.add_argument("--raiz", default=str(AQUI.parents[1]), help="carpeta raíz del proyecto (por defecto C:\\APD)")
    a = ap.parse_args()
    raiz = Path(a.raiz)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)
    log = Registro(EVIDENCIAS / f"ejecucion_{datetime.now():%Y%m%d_%H%M%S}.log")
    log(f"Enriquecimiento con Wikidata · {datetime.now():%Y-%m-%d %H:%M} · modo {'SIN RED (caché)' if a.sin_red else 'Wikidata en línea'}")
    log(f"Proyecto: {raiz} | URI municipio: {URI_MUNICIPIO} | URI operador: {URI_OPERADOR}")

    fm = municipios(raiz, not a.sin_red, log)
    comprobar_poblacion(raiz, fm, not a.sin_red, log)
    fo = operadores(not a.sin_red, log)
    generar_rdf(fm, fo, log)
    errores = sum(f["estado"] != "OK" for f in fm)
    log(f"\nFin. Municipios con incidencia: {errores}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
