"""
Limpieza y desanidado del CSV de Open Charge Map (OCM) - provincia de Alicante.

Entrada:
  - puntos_recarga_alicante.csv      (exportación de OCM; columnas AddressInfo y Connections
                                      vienen como diccionarios/listas de Python en texto)
  - municipios_alicante.geojson      (límites municipales con cod_ine y municipio)
  - provincias_limitrofes.geojson    (opcional, en la misma carpeta: Valencia, Murcia y Albacete,
                                      para no reasignar puntos que están en otra provincia)

Salida (carpeta salida/):
  - ocm_estaciones.csv               una fila por estación, con municipio INE asignado por coordenadas
  - ocm_conectores.csv               una fila por conector (tipo, potencia, cantidad)
  - ocm_serie_mensual_municipio.csv  altas y acumulado mensual por municipio (puntos y kW)
  - ocm_calidad.txt                  métricas de calidad (M1, M2, M3, M6)

Uso:
  python limpiar_ocm.py puntos_recarga_alicante.csv municipios_alicante.geojson

Requisitos: pip install pandas geopandas

Nota para el apartado 4: este script es el prototipo en Python. La limpieza debe rehacerse en
Pentaho; el cruce espacial (punto dentro de polígono) puede quedarse aquí o en PostGIS,
justificándolo, porque Pentaho no lo hace de forma nativa.
"""
import ast
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

# --- Tablas de referencia de OCM (https://api.openchargemap.io/v3/referencedata) ----------
USO = {
    1: "Público",
    2: "Privado - acceso restringido",
    3: "Privado - requiere aviso",
    4: "Público - requiere alta/tarjeta",
    5: "Público - pago in situ",
    6: "Privado - clientes/personal/visitas",
    7: "Público - requiere aviso",
}
USO_PUBLICO = {1, 4, 5, 7}

ESTADO = {
    0: "Desconocido",
    10: "Disponible",
    20: "En uso",
    30: "No disponible temporalmente",
    50: "Operativo",
    75: "Parcialmente operativo",
    100: "No operativo",
    150: "Planificado",
    200: "Eliminado",
    210: "Eliminado (duplicado)",
}
ESTADO_OPERATIVO = {10, 20, 50, 75}

CONECTOR = {
    1: "Tipo 1 (J1772)",
    2: "CHAdeMO",
    25: "Tipo 2 (base)",
    28: "Schuko",
    30: "Tesla (Model S/X)",
    32: "CCS (Tipo 1)",
    33: "CCS (Tipo 2)",
    1036: "Tipo 2 (manguera)",
}

UMBRAL_RAPIDA_KW = 50  # AFIR / métrica M11


def parsear(txt, vacio):
    """Convierte el texto con estructura de Python en dict/list; devuelve `vacio` si falla."""
    if pd.isna(txt):
        return vacio
    try:
        return ast.literal_eval(txt)
    except (ValueError, SyntaxError):
        return vacio


def main(ruta_csv, ruta_geo, salida="salida"):
    out = Path(salida)
    out.mkdir(exist_ok=True)

    df = pd.read_csv(ruta_csv, encoding="utf-8-sig")
    n_total = len(df)

    addr = df["AddressInfo"].map(lambda t: parsear(t, {}))
    conns = df["Connections"].map(lambda t: parsear(t, []))
    n_parseados = int(((addr.map(len) > 0) & conns.map(lambda l: isinstance(l, list))).sum())

    # --- Conectores: una fila por conector ------------------------------------------------
    filas = []
    for est_id, lista in zip(df["ID"], conns):
        for c in lista:
            filas.append({
                "id_estacion": est_id,
                "id_conector": c.get("ID"),
                "tipo_conector_id": c.get("ConnectionTypeID"),
                "tipo_conector": CONECTOR.get(c.get("ConnectionTypeID"), f"Otro ({c.get('ConnectionTypeID')})"),
                "potencia_kw": c.get("PowerKW"),
                "cantidad": c.get("Quantity") or 1,
                "corriente": {10: "AC monofásica", 20: "AC trifásica", 30: "DC"}.get(c.get("CurrentTypeID")),
                "estado_conector": ESTADO.get(c.get("StatusTypeID")),
            })
    con = pd.DataFrame(filas)
    con["potencia_kw"] = pd.to_numeric(con["potencia_kw"], errors="coerce")
    con.loc[con["potencia_kw"] <= 0, "potencia_kw"] = pd.NA
    con["kw_x_cantidad"] = con["potencia_kw"] * con["cantidad"]

    agg = con.groupby("id_estacion").agg(
        n_conectores=("cantidad", "sum"),
        potencia_max_kw=("potencia_kw", "max"),
        potencia_total_kw=("kw_x_cantidad", "sum"),
        tipos_conector=("tipo_conector", lambda s: "; ".join(sorted(set(s)))),
    )

    # --- Estaciones -----------------------------------------------------------------------
    est = pd.DataFrame({
        "id_estacion": df["ID"],
        "uuid": df["UUID"],
        "nombre": addr.map(lambda d: d.get("Title")),
        "direccion": addr.map(lambda d: d.get("AddressLine1")),
        "localidad_ocm": addr.map(lambda d: d.get("Town")),
        "cp": addr.map(lambda d: d.get("Postcode")),
        "lat": pd.to_numeric(addr.map(lambda d: d.get("Latitude")), errors="coerce"),
        "lon": pd.to_numeric(addr.map(lambda d: d.get("Longitude")), errors="coerce"),
        "operador_id": df["OperatorID"].astype("Int64"),
        "uso_id": df["UsageTypeID"].astype("Int64"),
        "estado_id": df["StatusTypeID"],
        "puntos_declarados": df["NumberOfPoints"].astype("Int64"),
        "coste": df["UsageCost"].str.strip(),
        "fecha_alta": pd.to_datetime(df["DateCreated"], utc=True, errors="coerce"),
        "fecha_ultima_verificacion": pd.to_datetime(df["DateLastVerified"], utc=True, errors="coerce"),
    })
    est["uso"] = est["uso_id"].map(USO)
    est["acceso_publico"] = est["uso_id"].isin(USO_PUBLICO)
    est["estado"] = est["estado_id"].map(ESTADO)
    est["operativo"] = est["estado_id"].isin(ESTADO_OPERATIVO)
    est = est.merge(agg, left_on="id_estacion", right_index=True, how="left")
    est["recarga_rapida"] = est["potencia_max_kw"] >= UMBRAL_RAPIDA_KW

    # --- Asignación de municipio por coordenadas ------------------------------------------
    muni = gpd.read_file(ruta_geo)[["cod_ine", "municipio", "geometry"]].to_crs(25830)
    pts = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est.lon, est.lat), crs=4326).to_crs(25830)
    dentro = gpd.sjoin(pts, muni, how="left", predicate="within").drop(columns="index_right")
    dentro = dentro[~dentro.index.duplicated()]
    dentro["asignacion"] = pd.NA
    # Los límites están simplificados: los puntos en la costa pueden quedar fuera por pocos
    # metros. Se asignan al municipio más cercano si está a menos de 2 km.
    # Excepción: si el punto cae dentro de una provincia limítrofe (Valencia, Murcia, Albacete)
    # y su CP no es de Alicante, no se reasigna: está fuera (p. ej. Repsol Santomera, en Murcia).
    sin = dentro["cod_ine"].isna()
    ruta_limitrofes = Path(ruta_geo).with_name("provincias_limitrofes.geojson")
    if ruta_limitrofes.exists() and sin.any():
        lim = gpd.read_file(ruta_limitrofes)[["provincia", "geometry"]].to_crs(25830)
        # Los límites están simplificados: si el CP es de Alicante (03xxx) se confía en el CP.
        cp_ali = dentro["cp"].astype(str).str.match(r"^03\d{3}")
        en_otra = gpd.sjoin(pts[sin & ~cp_ali], lim, how="inner", predicate="within")
        dentro.loc[en_otra.index.unique(), "provincia_real"] = en_otra.groupby(level=0)["provincia"].first()
        sin = sin & ~dentro.index.isin(en_otra.index)
    if sin.any():
        cerca = gpd.sjoin_nearest(pts[sin], muni, how="left", max_distance=2000, distance_col="dist_m")
        cerca = cerca[~cerca.index.duplicated()]
        dentro.loc[sin, ["cod_ine", "municipio"]] = cerca[["cod_ine", "municipio"]]
        dentro.loc[sin & dentro["cod_ine"].notna(), "asignacion"] = "más cercano (<2 km)"
    dentro.loc[dentro["cod_ine"].notna() & dentro["asignacion"].isna(), "asignacion"] = "dentro del polígono"
    dentro["fuera_provincia"] = dentro["cod_ine"].isna()

    est = pd.DataFrame(dentro.drop(columns="geometry"))
    est = est.sort_values("fecha_alta")
    est.to_csv(out / "ocm_estaciones.csv", index=False, encoding="utf-8-sig")
    con.to_csv(out / "ocm_conectores.csv", index=False, encoding="utf-8-sig")

    # --- Serie mensual por municipio (solo públicas, operativas o parciales) --------------
    base = est[est["acceso_publico"] & est["operativo"] & ~est["fuera_provincia"]].copy()
    base["mes"] = base["fecha_alta"].dt.tz_convert(None).dt.to_period("M")
    altas = (base.groupby(["cod_ine", "municipio", "mes"])
                 .agg(altas_estaciones=("id_estacion", "count"),
                      altas_conectores=("n_conectores", "sum"),
                      altas_kw=("potencia_total_kw", "sum"))
                 .reset_index())
    meses = pd.period_range(base["mes"].min(), base["mes"].max(), freq="M")
    rejilla = pd.MultiIndex.from_product(
        [base[["cod_ine", "municipio"]].drop_duplicates().itertuples(index=False), meses],
        names=["muni", "mes"]).to_frame(index=False)
    rejilla[["cod_ine", "municipio"]] = pd.DataFrame(rejilla.pop("muni").tolist(), index=rejilla.index)
    serie = rejilla.merge(altas, on=["cod_ine", "municipio", "mes"], how="left").fillna(
        {"altas_estaciones": 0, "altas_conectores": 0, "altas_kw": 0})
    serie = serie.sort_values(["cod_ine", "mes"])
    for col in ["altas_estaciones", "altas_conectores", "altas_kw"]:
        serie[col.replace("altas_", "acum_")] = serie.groupby("cod_ine")[col].cumsum()
    serie["mes"] = serie["mes"].astype(str)
    for col in ["altas_estaciones", "altas_conectores", "acum_estaciones", "acum_conectores"]:
        serie[col] = serie[col].astype(int)
    serie[["altas_kw", "acum_kw"]] = serie[["altas_kw", "acum_kw"]].round(1)
    serie = serie[["cod_ine", "municipio", "mes", "altas_estaciones", "acum_estaciones",
                   "altas_conectores", "acum_conectores", "altas_kw", "acum_kw"]]
    serie.to_csv(out / "ocm_serie_mensual_municipio.csv", index=False, encoding="utf-8-sig")

    # --- Métricas de calidad --------------------------------------------------------------
    completas = est[["potencia_max_kw", "tipos_conector", "operador_id", "uso_id"]].notna().all(axis=1)
    lineas = [
        f"Registros en el fichero: {n_total}",
        f"M1  Tasa de parseo: {n_parseados}/{n_total} = {n_parseados / n_total:.1%}",
        f"M2  Validez geográfica (dentro de la provincia): {(~est.fuera_provincia).sum()}/{n_total} = {(~est.fuera_provincia).mean():.1%}",
        f"     de ellos asignados al municipio más cercano (<2 km): {(est.asignacion == 'más cercano (<2 km)').sum()}",
        f"M3  Completitud (potencia, conector, operador, uso): {completas.sum()}/{n_total} = {completas.mean():.1%}",
        f"     sin operador: {est.operador_id.isna().sum()} · sin potencia: {est.potencia_max_kw.isna().sum()}",
        f"M6  Asignación a código INE: {est.cod_ine.notna().mean():.1%}",
        f"Municipios con al menos una estación pública operativa: {base.cod_ine.nunique()} de {len(muni)}",
        f"Estaciones públicas operativas: {len(base)} · conectores: {int(base.n_conectores.sum())} · kW: {base.potencia_total_kw.sum():,.0f}",
        f"Rango de fechas de alta: {est.fecha_alta.min():%Y-%m-%d} a {est.fecha_alta.max():%Y-%m-%d}",
        "",
        "Limitaciones:",
        " - OCM solo registra altas (DateCreated); las bajas no tienen fecha, por lo que el acumulado",
        "   es un máximo. DateCreated es la fecha de alta en OCM, no de instalación.",
        " - potencia_total_kw = suma de PowerKW x Quantity; en cargadores duales puede sobrestimar la",
        "   potencia simultánea real.",
        " - Estaciones fuera de la provincia (CP de otras provincias) se marcan con fuera_provincia.",
    ]
    (out / "ocm_calidad.txt").write_text("\n".join(lineas), encoding="utf-8")
    print("\n".join(lineas))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Uso: python limpiar_ocm.py puntos_recarga_alicante.csv municipios_alicante.geojson")
    main(sys.argv[1], sys.argv[2])
