
-- ============================================================
-- PROYECTO APD
-- Archivo: 08_ejecutar_carga_fact_punto_recarga.sql
-- Carga de conectores OCM de Alicante en el DW
--
-- Requisitos previos:
-- 1. Estaciones y conectores cargados en staging.
-- 2. Dimensiones de catalogo cargadas.
-- 3. Operadores OCM cargados y validados.
--
-- Una unica sentencia SQL, compatible con Pentaho.
-- ============================================================

INSERT INTO dw.fact_punto_recarga (
    fecha_id,
    municipio_id,
    fuente_id,
    acceso_id,
    operador_id,
    conector_id,
    rango_id,
    id_origen,
    id_conector_origen,
    es_operativo,
    geom,
    potencia_kw,
    num_tomas
)

SELECT
    t.fecha_id,

    COALESCE(
        m.municipio_id,
        ms.municipio_id
    ) AS municipio_id,

    f.fuente_id,

    a.acceso_id,

    o.operador_id,

    COALESCE(
        d.conector_id,
        9
    ) AS conector_id,

    r.rango_id,

    e.id_estacion::varchar AS id_origen,

    c.id_conector::varchar AS id_conector_origen,

    
    (
        e.operativo IS TRUE
        AND c.estado_conector IS NOT DISTINCT FROM 'Operativo'
    ) AS es_operativo,


    ST_SetSRID(
        ST_MakePoint(e.lon, e.lat),
        4326
    ) AS geom,

    c.potencia_kw,

    c.cantidad AS num_tomas


FROM stg.ocm_conectores c

JOIN stg.ocm_estaciones e
    ON c.id_estacion = e.id_estacion

JOIN dw.dim_tiempo t
    ON (
        e.fecha_ultima_verificacion
        AT TIME ZONE 'Europe/Madrid'
    )::date = t.fecha

LEFT JOIN dw.dim_municipio m
    ON e.cod_ine = m.cod_ine

LEFT JOIN dw.dim_municipio ms
    ON ms.cod_ine = '03000'
   AND m.municipio_id IS NULL

JOIN dw.dim_fuente f
    ON f.nombre = 'OCM'

JOIN dw.dim_acceso a
    ON a.tipo = CASE
        WHEN e.uso = 'Privado - clientes/personal/visitas'
            THEN 'Privado - clientes/personal'
        ELSE e.uso
    END

JOIN dw.dim_operador o
    ON o.id_ocm = e.operador_id_ocm

LEFT JOIN dw.dim_conector d
    ON d.id_ocm = c.id_tipo_conector

JOIN dw.dim_rango_potencia r
    ON c.potencia_kw >= r.kw_min
   AND (
       c.potencia_kw < r.kw_max
       OR r.kw_max IS NULL
   )

WHERE e.cod_ine LIKE '03%'
  AND LENGTH(e.cod_ine) = 5

-- No duplicar hechos ya existentes
ON CONFLICT (
    fecha_id,
    fuente_id,
    id_origen,
    id_conector_origen
)
DO NOTHING;
