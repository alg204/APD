"""
Carga de prueba del almacén con los datos reales, para comprobar el diseño (restricciones,
claves y vistas) antes de montar el ETL en Pentaho. NO sustituye a Pentaho: hace en Python lo
mismo que harán t01, t03 y t07, de forma simplificada.

Uso: python prueba_carga.py "dbname=apd_recarga user=postgres host=localhost"
"""
import glob
import json
import sys

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

DSN = sys.argv[1] if len(sys.argv) > 1 else "dbname=apd_recarga"
BASE = sys.argv[2] if len(sys.argv) > 2 else "."
con = psycopg2.connect(DSN)
cur = con.cursor()
cur.execute("SET search_path TO dw, public")

# --- Fichas municipales 2020-2025 -------------------------------------------------------
fichas = {}
for f in sorted(glob.glob(f"{BASE}/DatosMunicipalesGeneral_20*.xlsx")):
    anio = int(f[-9:-5])
    d = pd.read_excel(f, dtype={"Código INE": str})
    fichas[anio] = d[d["Código INE"].str.startswith("03")].set_index("Código INE")
ultima = fichas[max(fichas)]

# --- dim_municipio (t01) ----------------------------------------------------------------
geo = json.load(open(f"{BASE}/municipios_alicante.geojson", encoding="utf-8"))
parque = pd.read_csv(f"{BASE}/parque_electricos_alicante_202606.txt", sep="|",
                     encoding="latin-1", dtype=str)
con_codigo = set(parque["MUNICIPIO"].dropna())
filas = []
for ft in geo["features"]:
    cod = ft["properties"]["cod_ine"]
    g = ft["geometry"]
    if g["type"] == "Polygon":
        g = {"type": "MultiPolygon", "coordinates": [g["coordinates"]]}
    filas.append((cod, ultima.loc[cod, "Municipio"], cod in con_codigo, False, json.dumps(g)))
execute_values(cur, """INSERT INTO dim_municipio (cod_ine, nombre, mas_10000_hab, es_sin_especificar, geom)
                       VALUES %s""", filas,
               template="(%s, %s, %s, %s, ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326))")
cur.execute("""INSERT INTO dim_municipio (cod_ine, nombre, es_sin_especificar)
               VALUES ('03000', 'Alicante/Alacant (municipio sin especificar)', TRUE)""")
cur.execute("SELECT cod_ine, municipio_id FROM dim_municipio")
mun = dict(cur.fetchall())

# --- fact_parque_municipio (t07) --------------------------------------------------------
tur = parque[parque["TIPO_DGT"] == "TURISMOS"]
tur = tur.assign(MUNICIPIO=tur["MUNICIPIO"].fillna("SIN"))
ct = pd.crosstab(tur["MUNICIPIO"], tur["CATELECT"])
pct = (100 * ct["BEV"] / ct.sum(axis=1)).round(2)
pct_pequenos = pct["SIN"]
filas = []
for anio, d in fichas.items():
    for cod, r in d.iterrows():
        cero = int(r["Distintivo 0"])
        if cod in pct.index and cod != "SIN":
            p, origen = pct[cod], "municipio"
        else:
            p, origen = pct_pequenos, "grupo <10.000 hab"
        bev = round(cero * p / 100)
        pob = None if pd.isna(r["Población Total"]) else int(r["Población Total"])
        cond = None if pd.isna(r["Censo Conductores"]) else int(r["Censo Conductores"])
        filas.append((anio * 10000 + 1231, mun[cod], pob, cond, int(r["Parque Total"]),
                      int(r["Parque Turismos"]), int(r["Electrificado"]), cero,
                      int(r["Distintivo ECO"]), float(p), origen, bev, cero - bev))
execute_values(cur, "INSERT INTO fact_parque_municipio VALUES %s", filas)
print(f"fact_parque_municipio: {len(filas)} filas ({len(fichas)} años)")

# --- dim_operador + fact_punto_recarga (t03) --------------------------------------------
est = pd.read_csv(f"{BASE}/salida/ocm_estaciones.csv", dtype={"cod_ine": str})
cnx = pd.read_csv(f"{BASE}/salida/ocm_conectores.csv")
ops = sorted(est["operador_id"].dropna().astype(int).unique())
execute_values(cur, "INSERT INTO dim_operador (nombre_original, nombre_normalizado, id_ocm) VALUES %s",
               [(None, f"Operador OCM {o}", int(o)) for o in ops])
cur.execute("SELECT id_ocm, operador_id FROM dim_operador WHERE id_ocm IS NOT NULL")
op = dict(cur.fetchall())
cur.execute("SELECT operador_id FROM dim_operador WHERE nombre_normalizado = 'Desconocido'")
op_desc = cur.fetchone()[0]
cur.execute("SELECT tipo, acceso_id FROM dim_acceso"); acc = dict(cur.fetchall())
cur.execute("SELECT id_ocm, conector_id FROM dim_conector"); conn = dict(cur.fetchall())
cur.execute("SELECT conector_id FROM dim_conector WHERE tipo = 'Otro'"); otro = cur.fetchone()[0]
cur.execute("SELECT nombre, fuente_id FROM dim_fuente"); fue = dict(cur.fetchall())
cur.execute("SELECT rango_id, kw_min, kw_max FROM dim_rango_potencia"); rangos = cur.fetchall()
USO = {"Privado - clientes/personal/visitas": "Privado - clientes/personal"}

def rango(kw):
    for rid, lo, hi in rangos:
        if kw >= lo and (hi is None or kw < hi):
            return rid

d = cnx.merge(est, on="id_estacion")
descartes = {"fuera_provincia": int(d["fuera_provincia"].sum()),
             "potencia nula o > 400": int((d["potencia_kw"].isna() | (d["potencia_kw"] > 400)).sum())}
d = d[~d["fuera_provincia"] & d["potencia_kw"].notna() & (d["potencia_kw"] <= 400)]
filas = []
for r in d.itertuples():
    fecha = int(pd.Timestamp(r.fecha_alta).strftime("%Y%m%d"))
    uso = USO.get(r.uso, r.uso) if isinstance(r.uso, str) else "Desconocido"
    filas.append((fecha, mun[r.cod_ine], fue["OCM"], acc.get(uso, acc["Desconocido"]),
                  op.get(r.operador_id, op_desc) if pd.notna(r.operador_id) else op_desc,
                  conn.get(r.tipo_conector_id, otro), rango(r.potencia_kw),
                  str(r.id_estacion), str(r.id_conector), bool(r.operativo),
                  float(r.lon), float(r.lat), float(r.potencia_kw), int(r.cantidad)))
execute_values(cur, """INSERT INTO fact_punto_recarga (fecha_id, municipio_id, fuente_id, acceso_id,
                       operador_id, conector_id, rango_id, id_origen, id_conector_origen, es_operativo,
                       geom, potencia_kw, num_tomas) VALUES %s""", filas,
               template="(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,ST_SetSRID(ST_MakePoint(%s,%s),4326),%s,%s)")
print(f"fact_punto_recarga: {len(filas)} filas · descartadas: {descartes}")

# --- Comprobación espacial: ¿cada punto cae en el polígono de su municipio? -------------
cur.execute("""SELECT count(*) FILTER (WHERE ST_Contains(m.geom, f.geom)), count(*)
               FROM fact_punto_recarga f JOIN dim_municipio m USING (municipio_id)""")
print("Puntos dentro del polígono de su municipio: %s de %s" % cur.fetchone())

cur.execute("REFRESH MATERIALIZED VIEW mv_indicadores_municipio_anio")
con.commit()
