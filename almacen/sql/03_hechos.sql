-- =====================================================================================
-- 03_hechos.sql · Tablas de hechos y tabla de control del ETL
--
-- Esquema en constelación: tres hechos con granos distintos que comparten dim_tiempo y
-- dim_municipio. No se unen en una sola tabla porque mezclar el grano conector/fecha con el
-- grano municipio/año duplicaría las medidas.
-- =====================================================================================
SET search_path TO dw, public;

-- -------------------------------------------------------------------------------------
-- fact_punto_recarga
-- Grano: un conector (o grupo de conectores iguales) de una estación, en una fecha, según
-- una fuente.
--   · OCM: fecha = fecha de alta en OCM (DateCreated). No hay bajas: el acumulado es un máximo.
--   · DGT: fecha = fecha de captura del XML (foto diaria).
--   · OSM: fecha = fecha de la exportación de Overpass.
-- id_origen e id_conector_origen son dimensiones degeneradas (identificadores de la fuente).
-- -------------------------------------------------------------------------------------
CREATE TABLE fact_punto_recarga (
    hecho_id            BIGSERIAL     PRIMARY KEY,
    fecha_id            INTEGER       NOT NULL REFERENCES dim_tiempo (fecha_id),
    municipio_id        INTEGER       NOT NULL REFERENCES dim_municipio (municipio_id),
    fuente_id           SMALLINT      NOT NULL REFERENCES dim_fuente (fuente_id),
    acceso_id           SMALLINT      NOT NULL REFERENCES dim_acceso (acceso_id),
    operador_id         INTEGER       NOT NULL REFERENCES dim_operador (operador_id),
    conector_id         SMALLINT      NOT NULL REFERENCES dim_conector (conector_id),
    rango_id            SMALLINT      NOT NULL REFERENCES dim_rango_potencia (rango_id),
    id_origen           VARCHAR(64)   NOT NULL,          -- ID de la estación en la fuente
    id_conector_origen  VARCHAR(64)   NOT NULL,          -- ID del conector en la fuente
    es_operativo        BOOLEAN       NOT NULL,
    geom                geometry(Point, 4326) NOT NULL,
    -- medidas
    potencia_kw         NUMERIC(6,1)  NOT NULL CHECK (potencia_kw > 0 AND potencia_kw <= 400),
    num_tomas           SMALLINT      NOT NULL DEFAULT 1 CHECK (num_tomas > 0),
    potencia_total_kw   NUMERIC(8,1)  GENERATED ALWAYS AS (potencia_kw * num_tomas) STORED,
    es_rapido           BOOLEAN       GENERATED ALWAYS AS (potencia_kw >= 50) STORED,
    -- Una estación puede tener dos conectores del mismo tipo con potencias distintas
    -- (p. ej. CCS de 90 y de 360 kW), por eso la unicidad usa el ID del conector y no el tipo.
    CONSTRAINT uq_punto UNIQUE (fecha_id, fuente_id, id_origen, id_conector_origen)
);
COMMENT ON TABLE fact_punto_recarga IS 'Hecho de la red de recarga. Grano: conector de una estación, en una fecha, según una fuente';
COMMENT ON COLUMN fact_punto_recarga.potencia_kw IS 'Outliers: > 400 kW o < 1 kW se tratan en Pentaho antes de cargar';

-- -------------------------------------------------------------------------------------
-- fact_parque_municipio
-- Grano: un municipio a 31 de diciembre de cada año.
-- Fuentes: DatosMunicipalesGeneral_AAAA.xlsx (DGT) + microdatos del parque (reparto BEV/PHEV).
-- -------------------------------------------------------------------------------------
CREATE TABLE fact_parque_municipio (
    fecha_id            INTEGER  NOT NULL REFERENCES dim_tiempo (fecha_id),
    municipio_id        INTEGER  NOT NULL REFERENCES dim_municipio (municipio_id),
    -- medidas
    poblacion           INTEGER  CHECK (poblacion >= 0),  -- NULL en 03000
    censo_conductores   INTEGER  CHECK (censo_conductores >= 0),
    parque_total        INTEGER  NOT NULL CHECK (parque_total >= 0),
    parque_turismos     INTEGER  NOT NULL CHECK (parque_turismos >= 0),
    n_electrificado     INTEGER  NOT NULL CHECK (n_electrificado >= 0),
    n_distintivo_cero   INTEGER  NOT NULL CHECK (n_distintivo_cero >= 0),
    n_distintivo_eco    INTEGER  NOT NULL CHECK (n_distintivo_eco >= 0),
    pct_bev_aplicado    NUMERIC(5,2) CHECK (pct_bev_aplicado BETWEEN 0 AND 100),
    origen_pct_bev      VARCHAR(20)  CHECK (origen_pct_bev IN ('municipio', 'grupo <10.000 hab')),
    bev_estimado        INTEGER  CHECK (bev_estimado >= 0),
    phev_estimado       INTEGER  CHECK (phev_estimado >= 0),
    PRIMARY KEY (fecha_id, municipio_id),
    CHECK (parque_turismos <= parque_total),
    CHECK (bev_estimado IS NULL OR bev_estimado + phev_estimado = n_distintivo_cero)
);
COMMENT ON TABLE fact_parque_municipio IS 'Hecho del parque. Grano: municipio a 31/12 de cada año';
COMMENT ON COLUMN fact_parque_municipio.n_distintivo_cero IS 'Vehículos enchufables (BEV + PHEV > 40 km): el 98-99 % de los BEV y PHEV del parque tienen etiqueta CERO';
COMMENT ON COLUMN fact_parque_municipio.bev_estimado IS 'n_distintivo_cero × % BEV de turismos del parque de junio de 2026 (real en municipios > 10.000 hab.; del grupo sin municipio en el resto)';

-- -------------------------------------------------------------------------------------
-- fact_calidad_aire (ampliación)
-- Grano: estación × contaminante × año.
-- -------------------------------------------------------------------------------------
CREATE TABLE fact_calidad_aire (
    fecha_id          INTEGER       NOT NULL REFERENCES dim_tiempo (fecha_id),   -- 31/12 del año
    estacion_id       INTEGER       NOT NULL REFERENCES dim_estacion_aire (estacion_id),
    contaminante_id   SMALLINT      NOT NULL REFERENCES dim_contaminante (contaminante_id),
    municipio_id      INTEGER       NOT NULL REFERENCES dim_municipio (municipio_id),
    -- medidas
    media_anual_ugm3  NUMERIC(6,2)  NOT NULL CHECK (media_anual_ugm3 >= 0),
    pct_horas_validas NUMERIC(5,2)  NOT NULL CHECK (pct_horas_validas BETWEEN 0 AND 100),
    PRIMARY KEY (fecha_id, estacion_id, contaminante_id)
);
COMMENT ON TABLE fact_calidad_aire IS 'Ampliación. Grano: estación × contaminante × año. Solo años con ≥ 75 % de horas válidas';

-- -------------------------------------------------------------------------------------
-- etl.log_calidad · la escribe el paso de validación de Pentaho en cada carga (M1–M7)
-- -------------------------------------------------------------------------------------
CREATE TABLE etl.log_calidad (
    log_id          BIGSERIAL     PRIMARY KEY,
    ejecucion_id    VARCHAR(40)   NOT NULL,              -- ${Internal.Job.BatchID} o fecha-hora
    fecha_carga     TIMESTAMPTZ   NOT NULL DEFAULT now(),
    transformacion  VARCHAR(60)   NOT NULL,              -- p. ej. t03_puntos_ocm
    metrica         VARCHAR(10)   NOT NULL CHECK (metrica ~ '^M[0-9]{1,2}$'),
    descripcion     VARCHAR(120),
    numerador       BIGINT,
    denominador     BIGINT,
    valor           NUMERIC(7,3),                        -- en % salvo que se indique
    umbral          VARCHAR(20),
    cumple          BOOLEAN
);
COMMENT ON TABLE etl.log_calidad IS 'Métricas de calidad por carga: M1 parseo, M2 validez geográfica, M3 completitud, M4 cobertura, M5 duplicados, M6 asignación INE, M7 concordancia';
