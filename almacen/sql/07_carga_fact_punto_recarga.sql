
-- ============================================================
-- PROYECTO APD
-- Archivo: 07_carga_fact_punto_recarga.sql
-- Objetivo: cargar los conectores OCM de Alicante en el DW
-- ============================================================

--
-- Datos verificados:
-- 917 estaciones OCM en staging.
-- 1330 conectores OCM en staging.
-- 1324 conectores correspondientes a Alicante.
-- 7 conectores clasificados como "Otro".
-- 1 conector asociado al municipio técnico 03000.
--
-- Este script incluye:
-- 1. Consulta de previsualización.
-- 2. Comprobación de operadores.
-- 3. Inserción definitiva con transacción y control de errores.


-- ============================================================
-- PASO 1. PREVISUALIZACIÓN DE LOS DATOS
-- Esta consulta NO modifica ninguna tabla.
-- ============================================================

SELECT
    t.fecha_id,

    COALESCE(
        m.municipio_id,
        ms.municipio_id
    ) AS municipio_id,

    2 AS fuente_id,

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
        AND c.estado_conector = 'Operativo'
    ) AS es_operativo,

    ST_SetSRID(
        ST_MakePoint(e.lon, e.lat),
        4326
    ) AS geom,

    c.potencia_kw,

    c.cantidad AS num_tomas,

    c.kw_x_cantidad AS potencia_total_kw,

    (c.potencia_kw >= 50) AS es_rapido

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

JOIN dw.dim_acceso a
    ON a.tipo = CASE
        WHEN e.uso = 'Privado - clientes/personal/visitas'
            THEN 'Privado - clientes/personal'
        ELSE e.uso
    END

LEFT JOIN dw.dim_operador o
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

ORDER BY e.id_estacion, c.id_conector;


-- ============================================================
-- PASO 2. COMPROBAR LA DIMENSIÓN DE OPERADORES
-- Esta consulta NO modifica ninguna tabla.
-- ============================================================

SELECT
    COUNT(*) AS conectores_alicante,

    COUNT(o.operador_id) AS conectores_con_operador,

    COUNT(*) FILTER (
        WHERE o.operador_id IS NULL
    ) AS conectores_sin_operador

FROM stg.ocm_conectores c

JOIN stg.ocm_estaciones e
    ON c.id_estacion = e.id_estacion

LEFT JOIN dw.dim_operador o
    ON o.id_ocm = e.operador_id_ocm

WHERE e.cod_ine LIKE '03%'
  AND LENGTH(e.cod_ine) = 5;


-- ============================================================
-- PASO 3. CARGA DEFINITIVA DE HECHOS OCM
--
-- NO EJECUTAR HASTA COMPLETAR dw.dim_operador.
--
-- La transacción garantiza que, si se produce un error
-- durante la carga, los cambios no se confirmen.
-- ============================================================

BEGIN;


-- ------------------------------------------------------------
-- 3.1. Comprobar que todos los operadores están identificados
-- ------------------------------------------------------------

DO $$
BEGIN

    IF (
        SELECT COUNT(*)

        FROM stg.ocm_conectores c

        JOIN stg.ocm_estaciones e
            ON c.id_estacion = e.id_estacion

        LEFT JOIN dw.dim_operador o
            ON o.id_ocm = e.operador_id_ocm

        WHERE e.cod_ine LIKE '03%'
          AND LENGTH(e.cod_ine) = 5
          AND o.operador_id IS NULL

    ) > 0 THEN

        RAISE EXCEPTION
            'Carga cancelada: existen operadores OCM sin correspondencia';

    END IF;

END $$;


-- ------------------------------------------------------------
-- 3.2. Insertar los conectores OCM en la tabla de hechos
-- ------------------------------------------------------------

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
    num_tomas,
    potencia_total_kw,
    es_rapido
)

SELECT
    t.fecha_id,

    COALESCE(
        m.municipio_id,
        ms.municipio_id
    ),

    f.fuente_id,

    a.acceso_id,

    o.operador_id,

    COALESCE(
        d.conector_id,
        9
    ),

    r.rango_id,

    e.id_estacion::varchar,

    c.id_conector::varchar,

    (
        e.operativo IS TRUE
        AND c.estado_conector = 'Operativo'
    ),

    ST_SetSRID(
        ST_MakePoint(e.lon, e.lat),
        4326
    ),

    c.potencia_kw,

    c.cantidad,

    c.kw_x_cantidad,

    (c.potencia_kw >= 50)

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

ON CONFLICT (
    fecha_id,
    fuente_id,
    id_origen,
    id_conector_origen
)
DO NOTHING;


-- ------------------------------------------------------------
-- 3.3. Confirmar la transacción
-- ------------------------------------------------------------

COMMIT;


-- ============================================================
-- FIN DEL SCRIPT
-- ============================================================
