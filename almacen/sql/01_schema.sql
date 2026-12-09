-- =====================================================================================
-- Proyecto APD · Vehículo eléctrico y recarga en la provincia de Alicante
-- 01_schema.sql · Base de datos, extensiones y esquemas
--
-- SGBD: PostgreSQL 16 + PostGIS 3
-- Orden de ejecución: 01 → 02 → 03 → 04 → 05
--   psql -U postgres -f 01_schema.sql
--   psql -U postgres -d apd_recarga -f 02_dimensiones.sql   (y así con el resto)
--
-- Esquemas:
--   stg  → staging: tablas intermedias que escribe y lee Pentaho (fuente "BD" del enunciado)
--   dw   → almacén de datos: dimensiones, hechos y vistas
--   etl  → control de las cargas: log de calidad (métricas M1–M7)
-- =====================================================================================

-- Ejecutar conectado a la base "postgres". Si la base ya existe, este paso da error y se
-- puede ignorar.
CREATE DATABASE apd_recarga ENCODING 'UTF8' TEMPLATE template0;

\connect apd_recarga

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS dw;
CREATE SCHEMA IF NOT EXISTS etl;

COMMENT ON SCHEMA stg IS 'Staging: datos intermedios del ETL de Pentaho';
COMMENT ON SCHEMA dw  IS 'Almacén de datos: esquema en constelación (3 hechos, dimensiones compartidas municipio y tiempo)';
COMMENT ON SCHEMA etl IS 'Control del ETL: log de ejecuciones y métricas de calidad';

-- Usuario de Pentaho (cambiar la contraseña antes de usarlo)
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pentaho') THEN
    CREATE ROLE pentaho LOGIN PASSWORD 'cambiar_esta_clave';
  END IF;
END $$;
GRANT CONNECT ON DATABASE apd_recarga TO pentaho;
GRANT USAGE, CREATE ON SCHEMA stg, dw, etl TO pentaho;
ALTER DEFAULT PRIVILEGES IN SCHEMA stg, dw, etl GRANT ALL ON TABLES TO pentaho;
ALTER DEFAULT PRIVILEGES IN SCHEMA stg, dw, etl GRANT ALL ON SEQUENCES TO pentaho;
