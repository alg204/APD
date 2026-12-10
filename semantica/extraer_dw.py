import psycopg2
import json
import csv

CONSULTA = """
SELECT
    f.hecho_id,
    f.fecha_id,
    f.id_origen,
    f.id_conector_origen,
    f.es_operativo,
    f.potencia_kw,
    f.num_tomas,
    f.potencia_total_kw,
    f.es_rapido,
    ST_X(f.geom) AS longitud,
    ST_Y(f.geom) AS latitud,

    m.municipio_id,
    m.cod_ine,
    m.nombre AS municipio,
    m.nombre_val AS municipio_nombre_val,
    m.comarca,
    m.wikidata_qid AS municipio_wikidata_qid,

    o.operador_id,
    o.nombre_original AS operador_nombre_original,
    o.nombre_normalizado AS operador,
    o.id_ocm,
    o.wikidata_qid AS operador_wikidata_qid,

    c.conector_id,
    c.tipo AS conector_tipo,
    c.corriente,
    c.es_tipo2,
    c.es_ccs,
    c.es_chademo,
    c.es_schuko,
    c.es_tesla,

    a.acceso_id,
    a.tipo AS acceso_tipo,
    a.es_publico,
    a.de_pago,

    s.fuente_id,
    s.nombre AS fuente,
    s.descripcion AS fuente_descripcion,
    s.licencia AS fuente_licencia,
    s.url AS fuente_url,

    r.rango_id,
    r.etiqueta AS rango_potencia,
    r.kw_min,
    r.kw_max

FROM dw.fact_punto_recarga f
LEFT JOIN dw.dim_municipio m ON f.municipio_id = m.municipio_id
LEFT JOIN dw.dim_operador o ON f.operador_id = o.operador_id
LEFT JOIN dw.dim_conector c ON f.conector_id = c.conector_id
LEFT JOIN dw.dim_acceso a ON f.acceso_id = a.acceso_id
LEFT JOIN dw.dim_fuente s ON f.fuente_id = s.fuente_id
LEFT JOIN dw.dim_rango_potencia r ON f.rango_id = r.rango_id
ORDER BY f.hecho_id;
"""

conexion = psycopg2.connect(
    dbname="apd_recarga",
    user="postgres",
    host="/var/run/postgresql"
)

try:
    with conexion.cursor() as cursor:
        cursor.execute(CONSULTA)
        columnas = [desc[0] for desc in cursor.description]
        filas = cursor.fetchall()

    datos = [dict(zip(columnas, fila)) for fila in filas]

    with open("/tmp/puntos_recarga_dw.json", "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2, default=str)

    with open("/tmp/puntos_recarga_dw.csv", "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(datos)

    print("EXTRACCIÓN COMPLETADA")
    print(f"Registros extraídos: {len(datos)}")
    print(f"Columnas extraídas: {len(columnas)}")
    print("Archivos generados:")
    print("/tmp/puntos_recarga_dw.json")
    print("/tmp/puntos_recarga_dw.csv")

finally:
    conexion.close()
