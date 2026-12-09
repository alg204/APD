-- =====================================================================================
-- 04_indices.sql · Índices
--   · B-tree en todas las claves ajenas de los hechos (las consultas filtran y agrupan por ellas)
--   · GiST en las geometrías (cruce punto-en-polígono con ST_Contains y proximidad con ST_DWithin)
-- Las claves primarias y las restricciones UNIQUE ya crean su propio índice.
-- =====================================================================================
SET search_path TO dw, public;

-- fact_punto_recarga
CREATE INDEX ix_punto_fecha      ON fact_punto_recarga (fecha_id);
CREATE INDEX ix_punto_municipio  ON fact_punto_recarga (municipio_id);
CREATE INDEX ix_punto_fuente     ON fact_punto_recarga (fuente_id);
CREATE INDEX ix_punto_acceso     ON fact_punto_recarga (acceso_id);
CREATE INDEX ix_punto_operador   ON fact_punto_recarga (operador_id);
CREATE INDEX ix_punto_conector   ON fact_punto_recarga (conector_id);
CREATE INDEX ix_punto_rango      ON fact_punto_recarga (rango_id);
CREATE INDEX ix_punto_geom       ON fact_punto_recarga USING GIST (geom);

-- fact_parque_municipio (la PK ya cubre fecha_id, municipio_id)
CREATE INDEX ix_parque_municipio ON fact_parque_municipio (municipio_id);

-- fact_calidad_aire (la PK ya cubre fecha_id, estacion_id, contaminante_id)
CREATE INDEX ix_aire_municipio    ON fact_calidad_aire (municipio_id);
CREATE INDEX ix_aire_contaminante ON fact_calidad_aire (contaminante_id);

-- dimensiones
CREATE INDEX ix_tiempo_anio       ON dim_tiempo (anio);
CREATE INDEX ix_municipio_geom    ON dim_municipio USING GIST (geom);
CREATE INDEX ix_estacion_aire_geom ON dim_estacion_aire USING GIST (geom);
CREATE INDEX ix_estacion_aire_mun ON dim_estacion_aire (municipio_id);

-- log de calidad
CREATE INDEX ix_log_ejecucion ON etl.log_calidad (ejecucion_id, transformacion);
