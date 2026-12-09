-- APD - t01_dim_municipio: carga de staging a dimension municipal.
-- Fuente: stg.municipios_geojson (141 municipios del GeoJSON definitivo).
-- Esta carga conserva 138 geometrías poligonales aprovechables y el registro especial 03000.
-- Los municipios 03017, 03074 y 03109 permanecen en staging, sin geometría inventada.
-- Ejecutar DESPUES de que t01_dim_municipio.ktr termine correctamente.
-- Compatible con PostgreSQL/PostGIS. Reejecutable: usa ON CONFLICT.

BEGIN;

-- No modificar la dimension si staging no contiene la carga esperada.
DO $check$
DECLARE
    n_total integer;
    n_distintos integer;
    n_validos integer;
BEGIN
    SELECT COUNT(*), COUNT(DISTINCT cod_ine)
      INTO n_total, n_distintos
      FROM stg.municipios_geojson;

    IF n_total <> 141 OR n_distintos <> 141 THEN
        RAISE EXCEPTION 'Staging incompleto: % filas, % codigos distintos; se esperaban 141 y 141',
            n_total, n_distintos;
    END IF;

    WITH reparadas AS (
        SELECT ST_Multi(ST_CollectionExtract(
                   ST_MakeValid(ST_GeomFromGeoJSON(geometria_json)), 3)) AS geom
        FROM stg.municipios_geojson
    )
    SELECT COUNT(*) INTO n_validos
    FROM reparadas
    WHERE geom IS NOT NULL AND NOT ST_IsEmpty(geom)
      AND ST_IsValid(geom) AND ST_SRID(geom) = 4326;

    IF n_validos <> 138 THEN
        RAISE EXCEPTION 'Se esperaban 138 geometrías poligonales validas, hay %; revisar datos', n_validos;
    END IF;
END;
$check$;

WITH geometria_reparada AS (
    SELECT
        cod_ine,
        nombre_geojson,
        ST_Multi(ST_CollectionExtract(
            ST_MakeValid(ST_GeomFromGeoJSON(geometria_json)), 3
        )) AS geom
    FROM stg.municipios_geojson
)
INSERT INTO dw.dim_municipio (cod_ine, nombre, geom)
SELECT cod_ine, nombre_geojson, geom
FROM geometria_reparada
WHERE geom IS NOT NULL AND NOT ST_IsEmpty(geom)
  AND ST_IsValid(geom) AND ST_SRID(geom) = 4326
ON CONFLICT (cod_ine) DO UPDATE
SET nombre = EXCLUDED.nombre,
    geom = EXCLUDED.geom;

INSERT INTO dw.dim_municipio
    (cod_ine, nombre, es_sin_especificar, geom)
VALUES ('03000', 'Municipio sin especificar', TRUE, NULL)
ON CONFLICT (cod_ine) DO UPDATE
SET nombre = EXCLUDED.nombre,
    es_sin_especificar = EXCLUDED.es_sin_especificar,
    geom = EXCLUDED.geom;

-- Confirmar resultado mínimo de la carga, sin exigir que no existan otros datos
-- en esta dimensión si han sido incorporados posteriormente.
DO $check$
DECLARE
    n_normales integer;
    n_especial integer;
BEGIN
    SELECT COUNT(*) INTO n_normales
    FROM dw.dim_municipio
    WHERE cod_ine IN (SELECT cod_ine FROM stg.municipios_geojson)
      AND geom IS NOT NULL AND NOT ST_IsEmpty(geom)
      AND ST_IsValid(geom);

    SELECT COUNT(*) INTO n_especial
    FROM dw.dim_municipio
    WHERE cod_ine = '03000' AND es_sin_especificar AND geom IS NULL;

    IF n_normales <> 138 OR n_especial <> 1 THEN
        RAISE EXCEPTION 'Validación fallida: % municipios validos, % registro especial',
            n_normales, n_especial;
    END IF;
END;
$check$;

COMMIT;

-- Comprobación final, solo lectura.
SELECT
    (SELECT COUNT(*) FROM stg.municipios_geojson) AS filas_staging,
    (SELECT COUNT(*) FROM dw.dim_municipio) AS filas_dimension,
    (SELECT COUNT(*) FROM dw.dim_municipio WHERE geom IS NOT NULL) AS con_geometria,
    (SELECT COUNT(*) FROM dw.dim_municipio WHERE es_sin_especificar) AS sin_especificar;
