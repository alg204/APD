-- =====================================================================================
-- PROYECTO APD · Apartado 4
-- Archivo: 11_validacion_almacen.sql
-- Autor:   persona 3 (validación y control de calidad)
--
-- Controles técnicos de la carga del almacén apd_recarga. Se ejecuta DESPUÉS de las
-- cargas (al final de j00) o a mano desde pgAdmin / psql. Se puede repetir siempre.
--
-- SOLO LECTURA: no crea, modifica ni borra nada. Todas las sentencias son SELECT.
--
-- Parte 1 · RESUMEN: una sola consulta con una fila por control
--           (bloque, control, esperado, obtenido, estado OK / AVISO / ERROR, detalle).
-- Parte 2 · DETALLE: una consulta por control para ver las filas con problema.
--
-- Los valores esperados son los del conjunto de datos actual del proyecto
-- (OCM descargado en oct-2026, fichas DGT 2020-2025, GeoJSON de 141 municipios).
-- Si cambian los datos de origen, hay que actualizar la columna "esperado".
-- =====================================================================================

-- Todos los nombres van con esquema (dw., stg.) para poder usarlo también desde Pentaho.

-- =====================================================================================
-- PARTE 1 · RESUMEN DE CONTROLES
-- =====================================================================================
WITH
-- Estaciones de staging dentro de la provincia (código INE 03xxx de 5 cifras)
est_ali AS (
    SELECT * FROM stg.ocm_estaciones
    WHERE cod_ine ~ '^03[0-9]{3}$'
),
con_ali AS (
    SELECT c.* FROM stg.ocm_conectores c JOIN est_ali e USING (id_estacion)
),
f_ocm AS (
    SELECT f.* FROM dw.fact_punto_recarga f
    JOIN dw.dim_fuente s ON s.fuente_id = f.fuente_id AND s.nombre = 'OCM'
),
controles (orden, bloque, control, esperado, obtenido, tipo_fallo, detalle) AS (

    -- ---------------------------------------------------------------- A · RECUENTOS
    SELECT 1, 'A Recuentos', 'Municipios en dw.dim_municipio (141 + 03000)',
           142::bigint, (SELECT count(*) FROM dw.dim_municipio), 'ERROR',
           'Si faltan, sus hechos van a 03000 o se rechazan (ver detalle A1)'
    UNION ALL
    SELECT 2, 'A Recuentos', 'Miembro 03000 "sin especificar" presente',
           1, (SELECT count(*) FROM dw.dim_municipio WHERE cod_ine = '03000' AND es_sin_especificar), 'ERROR', NULL
    UNION ALL
    SELECT 3, 'A Recuentos', 'Días en dw.dim_tiempo (2015-01-01 a 2026-12-31)',
           4383, (SELECT count(*) FROM dw.dim_tiempo), 'ERROR', NULL
    UNION ALL
    SELECT 4, 'A Recuentos', 'Filas en dw.dim_fuente', 3, (SELECT count(*) FROM dw.dim_fuente), 'ERROR', 'DGT, OCM, OSM'
    UNION ALL
    SELECT 5, 'A Recuentos', 'Filas en dw.dim_acceso', 8, (SELECT count(*) FROM dw.dim_acceso), 'ERROR', NULL
    UNION ALL
    SELECT 6, 'A Recuentos', 'Filas en dw.dim_conector', 9, (SELECT count(*) FROM dw.dim_conector), 'ERROR', NULL
    UNION ALL
    SELECT 7, 'A Recuentos', 'Filas en dw.dim_rango_potencia', 4, (SELECT count(*) FROM dw.dim_rango_potencia), 'ERROR', NULL
    UNION ALL
    SELECT 8, 'A Recuentos', 'Operadores OCM en dw.dim_operador',
           (SELECT count(DISTINCT operador_id_ocm) FROM stg.ocm_estaciones),
           (SELECT count(*) FROM dw.dim_operador WHERE id_ocm IS NOT NULL), 'ERROR',
           'Esperado = operadores distintos en staging (46)'
    UNION ALL
    SELECT 9, 'A Recuentos', 'Miembro "Desconocido" de dw.dim_operador',
           1, (SELECT count(*) FROM dw.dim_operador WHERE nombre_normalizado = 'Desconocido' AND id_ocm IS NULL), 'ERROR', NULL
    UNION ALL
    SELECT 10, 'A Recuentos', 'Estaciones en stg.ocm_estaciones', 917, (SELECT count(*) FROM stg.ocm_estaciones), 'ERROR', NULL
    UNION ALL
    SELECT 11, 'A Recuentos', 'Conectores en stg.ocm_conectores', 1330, (SELECT count(*) FROM stg.ocm_conectores), 'ERROR', NULL
    UNION ALL
    SELECT 12, 'A Recuentos', 'Hechos OCM = conectores de staging en Alicante',
           (SELECT count(*) FROM con_ali), (SELECT count(*) FROM f_ocm), 'ERROR',
           'Si falta alguno, la carga lo ha perdido en un JOIN (ver detalle A12)'
    UNION ALL
    SELECT 13, 'A Recuentos', 'Estaciones distintas en el hecho OCM',
           (SELECT count(*) FROM est_ali e WHERE EXISTS (SELECT 1 FROM stg.ocm_conectores c WHERE c.id_estacion = e.id_estacion)),
           (SELECT count(DISTINCT id_origen) FROM f_ocm), 'ERROR', NULL
    UNION ALL
    SELECT 14, 'A Recuentos', 'Filas en dw.fact_parque_municipio (142 x 6 años)',
           852, (SELECT count(*) FROM dw.fact_parque_municipio), 'ERROR',
           'Las que faltan están en datos/calidad/rechazos_carga_parque.csv'
    UNION ALL
    SELECT 15, 'A Recuentos', 'Filas en dw.mv_indicadores_municipio_anio (141 x 6 años)',
           846, (SELECT count(*) FROM dw.mv_indicadores_municipio_anio), 'ERROR',
           'Excluye 03000. Si sale 0, falta REFRESH MATERIALIZED VIEW'

    -- ---------------------------------------------------------------- B · NULOS
    UNION ALL
    SELECT 20, 'B Nulos', 'Estaciones de staging sin coordenadas',
           0, (SELECT count(*) FROM stg.ocm_estaciones WHERE lat IS NULL OR lon IS NULL), 'ERROR', NULL
    UNION ALL
    SELECT 21, 'B Nulos', 'Estaciones de staging sin operador, uso o fecha',
           0, (SELECT count(*) FROM stg.ocm_estaciones
               WHERE operador_id_ocm IS NULL OR uso IS NULL OR fecha_ultima_verificacion IS NULL), 'ERROR', NULL
    UNION ALL
    SELECT 22, 'B Nulos', 'Conectores de staging sin tipo, potencia o cantidad',
           0, (SELECT count(*) FROM stg.ocm_conectores
               WHERE id_tipo_conector IS NULL OR potencia_kw IS NULL OR cantidad IS NULL), 'ERROR', NULL
    UNION ALL
    SELECT 23, 'B Nulos', 'Hechos OCM sin geometría o con geometría vacía',
           0, (SELECT count(*) FROM f_ocm WHERE geom IS NULL OR ST_IsEmpty(geom)), 'ERROR', NULL
    UNION ALL
    SELECT 24, 'B Nulos', 'Parque sin población (salvo 03000)',
           0, (SELECT count(*) FROM dw.fact_parque_municipio p JOIN dw.dim_municipio m USING (municipio_id)
               WHERE p.poblacion IS NULL AND NOT m.es_sin_especificar), 'ERROR', NULL
    UNION ALL
    SELECT 25, 'B Nulos', 'Municipios reales sin geometría o con geometría no válida',
           0, (SELECT count(*) FROM dw.dim_municipio
               WHERE NOT es_sin_especificar AND (geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom))), 'AVISO',
           'Municipio sin polígono: no se le pueden asignar puntos por geometría'

    -- ---------------------------------------------------------------- C · DUPLICADOS
    UNION ALL
    SELECT 30, 'C Duplicados', 'Estaciones repetidas en staging',
           0, (SELECT count(*) - count(DISTINCT id_estacion) FROM stg.ocm_estaciones), 'ERROR', NULL
    UNION ALL
    SELECT 31, 'C Duplicados', 'Conectores repetidos en staging (estación, conector)',
           0, (SELECT count(*) - count(DISTINCT (id_estacion, id_conector)) FROM stg.ocm_conectores), 'ERROR', NULL
    UNION ALL
    SELECT 32, 'C Duplicados', 'Conector cargado más de una vez en el hecho (con cualquier fecha)',
           0, (SELECT count(*) - count(DISTINCT (fuente_id, id_origen, id_conector_origen)) FROM dw.fact_punto_recarga), 'ERROR',
           'La clave única incluye fecha_id: si OCM cambia la fecha, se duplicaría'
    UNION ALL
    SELECT 33, 'C Duplicados', 'Nombres de operador repetidos',
           0, (SELECT count(*) - count(DISTINCT lower(nombre_normalizado)) FROM dw.dim_operador), 'ERROR', NULL
    UNION ALL
    SELECT 34, 'C Duplicados', 'Parque: (fecha, municipio) repetidos',
           0, (SELECT count(*) - count(DISTINCT (fecha_id, municipio_id)) FROM dw.fact_parque_municipio), 'ERROR', NULL

    -- ---------------------------------------------------------------- D · RELACIONES Y CLAVES
    UNION ALL
    SELECT 40, 'D Relaciones', 'Conectores de staging sin estación',
           0, (SELECT count(*) FROM stg.ocm_conectores c
               WHERE NOT EXISTS (SELECT 1 FROM stg.ocm_estaciones e WHERE e.id_estacion = c.id_estacion)), 'ERROR', NULL
    UNION ALL
    SELECT 41, 'D Relaciones', 'Estaciones de staging sin conectores',
           0, (SELECT count(*) FROM stg.ocm_estaciones e
               WHERE NOT EXISTS (SELECT 1 FROM stg.ocm_conectores c WHERE c.id_estacion = e.id_estacion)), 'AVISO', NULL
    UNION ALL
    SELECT 42, 'D Relaciones', 'Operadores de staging sin fila en dw.dim_operador',
           0, (SELECT count(DISTINCT e.operador_id_ocm) FROM stg.ocm_estaciones e
               WHERE NOT EXISTS (SELECT 1 FROM dw.dim_operador o WHERE o.id_ocm = e.operador_id_ocm)), 'ERROR',
           'La carga 08 haría desaparecer sus conectores sin avisar'
    UNION ALL
    SELECT 43, 'D Relaciones', 'Hechos con operador "Desconocido"',
           0, (SELECT count(*) FROM f_ocm f JOIN dw.dim_operador o USING (operador_id) WHERE o.id_ocm IS NULL), 'AVISO', NULL
    UNION ALL
    SELECT 44, 'D Relaciones', 'Hechos con estación que no está en staging',
           0, (SELECT count(*) FROM f_ocm f
               WHERE NOT EXISTS (SELECT 1 FROM stg.ocm_estaciones e WHERE e.id_estacion::varchar = f.id_origen)), 'ERROR', NULL
    UNION ALL
    SELECT 45, 'D Relaciones', 'Hechos cuyo operador no coincide con el de staging',
           0, (SELECT count(*) FROM f_ocm f JOIN dw.dim_operador o USING (operador_id)
               JOIN stg.ocm_estaciones e ON e.id_estacion::varchar = f.id_origen
               WHERE o.id_ocm IS DISTINCT FROM e.operador_id_ocm), 'ERROR', NULL
    UNION ALL
    SELECT 46, 'D Relaciones', 'Hechos cuyo tipo de conector no coincide con staging',
           0, (SELECT count(*) FROM f_ocm f JOIN dw.dim_conector d USING (conector_id)
               JOIN stg.ocm_conectores c ON c.id_estacion::varchar = f.id_origen AND c.id_conector::varchar = f.id_conector_origen
               WHERE d.id_ocm IS NOT NULL AND d.id_ocm <> c.id_tipo_conector), 'ERROR', NULL
    UNION ALL
    SELECT 47, 'D Relaciones', 'Conectores clasificados como "Otro"',
           (SELECT count(*) FROM con_ali c WHERE NOT EXISTS (SELECT 1 FROM dw.dim_conector d WHERE d.id_ocm = c.id_tipo_conector)),
           (SELECT count(*) FROM f_ocm f JOIN dw.dim_conector d USING (conector_id) WHERE d.tipo = 'Otro'), 'ERROR',
           'Tipos de OCM que no están en el catálogo (13, 16, 17, 18)'
    UNION ALL
    SELECT 48, 'D Relaciones', 'Hechos con acceso distinto al uso de staging',
           0, (SELECT count(*) FROM f_ocm f JOIN dw.dim_acceso a USING (acceso_id)
               JOIN stg.ocm_estaciones e ON e.id_estacion::varchar = f.id_origen
               WHERE a.tipo <> CASE WHEN e.uso = 'Privado - clientes/personal/visitas'
                                    THEN 'Privado - clientes/personal' ELSE e.uso END), 'ERROR', NULL

    -- ---------------------------------------------------------------- E · GEOGRAFÍA
    UNION ALL
    SELECT 50, 'E Geografía', 'Estaciones de staging fuera de la provincia (excluidas de la carga)',
           2, (SELECT count(*) FROM stg.ocm_estaciones WHERE cod_ine IS NULL OR cod_ine !~ '^03[0-9]{3}$'), 'AVISO',
           'Torrent (Valencia) y Santomera (Murcia): se anuncian "Dir. Alicante" en OCM'
    UNION ALL
    SELECT 51, 'E Geografía', 'Estaciones cuyo código INE no existe en dw.dim_municipio',
           0, (SELECT count(*) FROM est_ali e WHERE NOT EXISTS (SELECT 1 FROM dw.dim_municipio m WHERE m.cod_ine = e.cod_ine)), 'ERROR',
           'La carga las manda a 03000 en lugar de a su municipio'
    UNION ALL
    SELECT 52, 'E Geografía', 'Hechos OCM asignados al municipio técnico 03000',
           0, (SELECT count(*) FROM f_ocm f JOIN dw.dim_municipio m USING (municipio_id) WHERE m.cod_ine = '03000'), 'ERROR',
           'OCM siempre trae coordenadas: ninguna estación debería quedar sin municipio'
    UNION ALL
    SELECT 53, 'E Geografía', 'Hechos con municipio distinto al código INE de staging',
           0, (SELECT count(*) FROM f_ocm f JOIN dw.dim_municipio m USING (municipio_id)
               JOIN stg.ocm_estaciones e ON e.id_estacion::varchar = f.id_origen
               WHERE m.cod_ine <> e.cod_ine AND m.cod_ine <> '03000'), 'ERROR', NULL
    UNION ALL
    SELECT 54, 'E Geografía', 'Estaciones fuera del polígono de su municipio (a menos de 2 km)',
           18, (SELECT count(DISTINCT f.id_origen) FROM f_ocm f JOIN dw.dim_municipio m USING (municipio_id)
                WHERE m.geom IS NOT NULL AND NOT ST_Intersects(m.geom, f.geom)
                  AND ST_DWithin(m.geom::geography, f.geom::geography, 2000)), 'AVISO',
           'Asignadas por cercanía en la limpieza (costa y límites municipales)'
    UNION ALL
    SELECT 55, 'E Geografía', 'Estaciones a más de 2 km de su municipio',
           0, (SELECT count(DISTINCT f.id_origen) FROM f_ocm f JOIN dw.dim_municipio m USING (municipio_id)
               WHERE m.geom IS NOT NULL AND NOT ST_DWithin(m.geom::geography, f.geom::geography, 2000)), 'ERROR', NULL
    UNION ALL
    SELECT 56, 'E Geografía', 'Geometrías de hechos con SRID distinto de 4326',
           0, (SELECT count(*) FROM dw.fact_punto_recarga WHERE ST_SRID(geom) <> 4326), 'ERROR', NULL

    -- ---------------------------------------------------------------- F · COHERENCIA
    UNION ALL
    SELECT 60, 'F Coherencia', 'Potencia fuera de su rango de potencia',
           0, (SELECT count(*) FROM dw.fact_punto_recarga f JOIN dw.dim_rango_potencia r USING (rango_id)
               WHERE f.potencia_kw < r.kw_min OR (r.kw_max IS NOT NULL AND f.potencia_kw >= r.kw_max)), 'ERROR', NULL
    UNION ALL
    SELECT 61, 'F Coherencia', 'es_rapido no coincide con el rango (Rápida / Ultrarrápida)',
           0, (SELECT count(*) FROM dw.fact_punto_recarga f JOIN dw.dim_rango_potencia r USING (rango_id)
               WHERE f.es_rapido <> (r.kw_min >= 50)), 'ERROR', NULL
    UNION ALL
    SELECT 62, 'F Coherencia', 'Potencia o tomas distintas de staging',
           0, (SELECT count(*) FROM f_ocm f
               JOIN stg.ocm_conectores c ON c.id_estacion::varchar = f.id_origen AND c.id_conector::varchar = f.id_conector_origen
               WHERE f.potencia_kw <> round(c.potencia_kw, 1) OR f.num_tomas <> c.cantidad), 'ERROR', NULL
    UNION ALL
    SELECT 63, 'F Coherencia', 'Hecho con fecha posterior a hoy',
           0, (SELECT count(*) FROM dw.fact_punto_recarga f JOIN dw.dim_tiempo t USING (fecha_id) WHERE t.fecha > current_date), 'ERROR', NULL
    UNION ALL
    SELECT 64, 'F Coherencia', 'Años 2020-2025 sin ningún punto público en toda la provincia',
           0, (SELECT count(*) FROM (SELECT anio FROM dw.mv_indicadores_municipio_anio
                                     GROUP BY anio HAVING sum(n_puntos_publicos) = 0) s), 'ERROR',
           'v_red_anual acumula altas: fecha_id debería ser la fecha de alta, no la de verificación'
    UNION ALL
    SELECT 65, 'F Coherencia', 'Parque: BEV + PHEV distinto de la etiqueta CERO',
           0, (SELECT count(*) FROM dw.fact_parque_municipio WHERE bev_estimado + phev_estimado <> n_distintivo_cero), 'ERROR', NULL
    UNION ALL
    SELECT 66, 'F Coherencia', 'Parque: turismos mayor que el parque total',
           0, (SELECT count(*) FROM dw.fact_parque_municipio WHERE parque_turismos > parque_total), 'ERROR', NULL
    UNION ALL
    SELECT 67, 'F Coherencia', 'Conector "Otro" con marcas de tipo (one-hot) activadas',
           0, (SELECT count(*) FROM dw.dim_conector WHERE tipo = 'Otro' AND (es_tipo2 OR es_ccs OR es_chademo OR es_schuko OR es_tesla)), 'ERROR', NULL
    UNION ALL
    SELECT 68, 'F Coherencia', 'Conectores conocidos sin tipo de corriente o sin marca one-hot',
           0, (SELECT count(*) FROM dw.dim_conector WHERE tipo <> 'Otro' AND tipo <> 'Tipo 1 (J1772)'
               AND (corriente IS NULL OR NOT (es_tipo2 OR es_ccs OR es_chademo OR es_schuko OR es_tesla))), 'ERROR', NULL
)
SELECT bloque,
       control,
       esperado,
       obtenido,
       CASE WHEN obtenido = esperado THEN 'OK' ELSE tipo_fallo END AS estado,
       CASE WHEN obtenido = esperado THEN NULL ELSE detalle END    AS detalle
FROM controles
ORDER BY orden;


-- =====================================================================================
-- PARTE 2 · DETALLE DE LOS CONTROLES (ejecutar la que interese)
-- =====================================================================================

-- A1 · Municipios del GeoJSON que no están en dw.dim_municipio (y por qué)
SELECT s.cod_ine, s.nombre_geojson,
       ST_IsValid(ST_GeomFromGeoJSON(s.geometria_json))                                   AS geometria_valida,
       ST_IsEmpty(ST_CollectionExtract(ST_MakeValid(ST_GeomFromGeoJSON(s.geometria_json)), 3)) AS vacia_tras_reparar
FROM stg.municipios_geojson s
WHERE NOT EXISTS (SELECT 1 FROM dw.dim_municipio m WHERE m.cod_ine = s.cod_ine)
ORDER BY s.cod_ine;

-- A12 · Conectores de staging en Alicante que no han llegado al hecho, con la dimensión que falla
SELECT c.id_estacion, c.id_conector, e.cod_ine, e.uso, e.operador_id_ocm, c.potencia_kw,
       (SELECT count(*) FROM dw.dim_operador o WHERE o.id_ocm = e.operador_id_ocm) = 0 AS sin_operador,
       (SELECT count(*) FROM dw.dim_tiempo t
         WHERE t.fecha = (e.fecha_ultima_verificacion AT TIME ZONE 'Europe/Madrid')::date) = 0 AS sin_fecha
FROM stg.ocm_conectores c
JOIN stg.ocm_estaciones e USING (id_estacion)
WHERE e.cod_ine ~ '^03[0-9]{3}$'
  AND NOT EXISTS (SELECT 1 FROM dw.fact_punto_recarga f
                  WHERE f.id_origen = c.id_estacion::varchar AND f.id_conector_origen = c.id_conector::varchar)
ORDER BY c.id_estacion, c.id_conector;

-- E50 · Estaciones fuera de la provincia
SELECT id_estacion, nombre, localidad, lat, lon, cod_ine
FROM stg.ocm_estaciones
WHERE cod_ine IS NULL OR cod_ine !~ '^03[0-9]{3}$';

-- E51 / E52 · Estaciones con código INE que no existe en la dimensión, y hechos en 03000
SELECT e.id_estacion, e.nombre, e.localidad, e.cod_ine AS cod_ine_staging,
       m.cod_ine AS cod_ine_en_hecho, count(f.hecho_id) AS conectores
FROM stg.ocm_estaciones e
LEFT JOIN dw.fact_punto_recarga f ON f.id_origen = e.id_estacion::varchar
LEFT JOIN dw.dim_municipio m ON m.municipio_id = f.municipio_id
WHERE e.cod_ine ~ '^03[0-9]{3}$'
  AND (NOT EXISTS (SELECT 1 FROM dw.dim_municipio d WHERE d.cod_ine = e.cod_ine) OR m.cod_ine = '03000')
GROUP BY 1, 2, 3, 4, 5;

-- E54 / E55 · Estaciones fuera del polígono de su municipio, con la distancia
SELECT DISTINCT f.id_origen, e.nombre, m.cod_ine, m.nombre AS municipio,
       round(ST_Distance(m.geom::geography, f.geom::geography)::numeric) AS distancia_m
FROM dw.fact_punto_recarga f
JOIN dw.dim_municipio m USING (municipio_id)
JOIN stg.ocm_estaciones e ON e.id_estacion::varchar = f.id_origen
WHERE m.geom IS NOT NULL AND NOT ST_Intersects(m.geom, f.geom)
ORDER BY distancia_m DESC;

-- D47 · Conectores "Otro": tipo original de OCM
SELECT c.id_tipo_conector, c.tipo_conector, count(*) AS conectores
FROM dw.fact_punto_recarga f
JOIN dw.dim_conector d USING (conector_id)
JOIN stg.ocm_conectores c ON c.id_estacion::varchar = f.id_origen AND c.id_conector::varchar = f.id_conector_origen
WHERE d.tipo = 'Otro'
GROUP BY 1, 2 ORDER BY 3 DESC;

-- F64 · Puntos públicos por año en los indicadores (debería crecer desde 2020)
SELECT anio, sum(n_estaciones_publicas) AS estaciones, sum(n_puntos_publicos) AS puntos,
       count(*) FILTER (WHERE sin_recarga) AS municipios_sin_recarga
FROM dw.mv_indicadores_municipio_anio
GROUP BY anio ORDER BY anio;

-- F64 · Año de la fecha usada en el hecho (verificación) frente al año de alta en OCM
SELECT t.anio AS anio_fecha_hecho, count(*) AS conectores, count(DISTINCT f.id_origen) AS estaciones
FROM dw.fact_punto_recarga f JOIN dw.dim_tiempo t USING (fecha_id)
GROUP BY 1 ORDER BY 1;

-- Resumen de la red cargada (para la memoria)
SELECT count(*)                                   AS conectores,
       count(DISTINCT id_origen)                  AS estaciones,
       count(*) FILTER (WHERE es_operativo)       AS conectores_operativos,
       count(*) FILTER (WHERE es_rapido)          AS conectores_rapidos,
       sum(potencia_total_kw)                     AS kw_totales,
       count(DISTINCT municipio_id)               AS municipios_con_recarga
FROM dw.fact_punto_recarga;
