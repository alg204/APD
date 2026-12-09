-- =====================================================================================
-- 02_dimensiones.sql · Tablas de dimensiones y carga de las dimensiones estáticas
--
-- Dimensiones compartidas por los hechos (conformadas): dim_tiempo y dim_municipio.
-- Todas usan clave sustituta (serial); la clave natural queda como UNIQUE.
--
-- Se cargan aquí (son catálogos fijos): dim_tiempo, dim_fuente, dim_acceso, dim_conector,
-- dim_rango_potencia, dim_contaminante y el miembro "Desconocido" de dim_operador.
-- Las carga Pentaho: dim_municipio (t01), dim_operador (t03) y dim_estacion_aire (aire).
-- =====================================================================================
SET search_path TO dw, public;

-- -------------------------------------------------------------------------------------
-- dim_tiempo · grano: día. Calendario 2015-01-01 a 2026-12-31
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_tiempo (
    fecha_id      INTEGER     PRIMARY KEY,               -- AAAAMMDD, p. ej. 20261231
    fecha         DATE        NOT NULL UNIQUE,
    dia           SMALLINT    NOT NULL CHECK (dia BETWEEN 1 AND 31),
    mes           SMALLINT    NOT NULL CHECK (mes BETWEEN 1 AND 12),
    trimestre     SMALLINT    NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    anio          SMALLINT    NOT NULL,
    nombre_mes    VARCHAR(12) NOT NULL,
    es_fin_anio   BOOLEAN     NOT NULL,                  -- 31/12: fecha de los hechos anuales
    es_post_afir  BOOLEAN     NOT NULL                   -- AFIR aplicable desde el 13/04/2024
);
COMMENT ON TABLE dim_tiempo IS 'Calendario diario 2015-2026. fecha_id = AAAAMMDD';

INSERT INTO dim_tiempo
SELECT to_char(d, 'YYYYMMDD')::int,
       d::date,
       extract(day FROM d), extract(month FROM d), extract(quarter FROM d), extract(year FROM d),
       (ARRAY['enero','febrero','marzo','abril','mayo','junio','julio','agosto',
              'septiembre','octubre','noviembre','diciembre'])[extract(month FROM d)],
       (extract(month FROM d) = 12 AND extract(day FROM d) = 31),
       d >= DATE '2024-04-13'
FROM generate_series(DATE '2015-01-01', DATE '2026-12-31', INTERVAL '1 day') AS d;

-- -------------------------------------------------------------------------------------
-- dim_municipio · 141 municipios + 03000 "municipio sin especificar" de la DGT
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_municipio (
    municipio_id        SERIAL        PRIMARY KEY,
    cod_ine             CHAR(5)       NOT NULL UNIQUE CHECK (cod_ine ~ '^03[0-9]{3}$'),
    nombre              VARCHAR(100)  NOT NULL,          -- nombre normalizado (DGT 2025)
    nombre_val          VARCHAR(100),                    -- forma en valenciano, si difiere
    comarca             VARCHAR(60),
    superficie_km2      NUMERIC(8,2)  CHECK (superficie_km2 > 0),
    mas_10000_hab       BOOLEAN,                         -- la DGT solo publica el municipio en el parque si > 10.000 hab.
    es_sin_especificar  BOOLEAN       NOT NULL DEFAULT FALSE,  -- 03000: sin geometría ni población
    wikidata_qid        VARCHAR(12)   CHECK (wikidata_qid ~ '^Q[0-9]+$'),
    geom                geometry(MultiPolygon, 4326),
    CHECK (es_sin_especificar OR geom IS NOT NULL)
);
COMMENT ON TABLE dim_municipio IS 'Municipios de la provincia de Alicante. Clave natural: código INE. Carga: t01_dim_municipio.ktr';
COMMENT ON COLUMN dim_municipio.nombre IS 'Los nombres cambian entre años (Adsubia → Atzúbia, l''): unir siempre por cod_ine';

-- -------------------------------------------------------------------------------------
-- dim_fuente
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_fuente (
    fuente_id   SMALLSERIAL  PRIMARY KEY,
    nombre      VARCHAR(20)  NOT NULL UNIQUE,
    descripcion VARCHAR(120),
    licencia    VARCHAR(40),
    url         TEXT
);
INSERT INTO dim_fuente (nombre, descripcion, licencia, url) VALUES
 ('DGT', 'Punto de Acceso Nacional, XML DATEX II', 'Reutilización (Ley 37/2007)', 'https://nap.dgt.es'),
 ('OCM', 'Open Charge Map',                       'CC BY 4.0',                   'https://openchargemap.org'),
 ('OSM', 'OpenStreetMap (Overpass)',              'ODbL 1.0',                    'https://www.openstreetmap.org');

-- -------------------------------------------------------------------------------------
-- dim_acceso · a partir de UsageTypeID de OCM (y del acceso en DATEX II)
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_acceso (
    acceso_id   SMALLSERIAL  PRIMARY KEY,
    tipo        VARCHAR(40)  NOT NULL UNIQUE,
    es_publico  BOOLEAN      NOT NULL,
    de_pago     BOOLEAN                                   -- NULL = desconocido
);
INSERT INTO dim_acceso (tipo, es_publico, de_pago) VALUES
 ('Público',                          TRUE,  NULL),
 ('Público - requiere alta/tarjeta',  TRUE,  TRUE),
 ('Público - pago in situ',           TRUE,  TRUE),
 ('Público - requiere aviso',         TRUE,  NULL),
 ('Privado - acceso restringido',     FALSE, NULL),
 ('Privado - requiere aviso',         FALSE, NULL),
 ('Privado - clientes/personal',      FALSE, NULL),
 ('Desconocido',                      FALSE, NULL);

-- -------------------------------------------------------------------------------------
-- dim_operador · la carga Pentaho (t03). Miembro por defecto para operador vacío
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_operador (
    operador_id         SERIAL        PRIMARY KEY,
    nombre_original     VARCHAR(120),                    -- tal como viene en la fuente
    nombre_normalizado  VARCHAR(120)  NOT NULL UNIQUE,   -- sin espacios dobles, mayúsculas homogéneas
    id_ocm              INTEGER       UNIQUE,            -- OperatorID de Open Charge Map
    wikidata_qid        VARCHAR(12)   CHECK (wikidata_qid ~ '^Q[0-9]+$')
);
INSERT INTO dim_operador (nombre_original, nombre_normalizado) VALUES (NULL, 'Desconocido');

-- -------------------------------------------------------------------------------------
-- dim_conector · one-hot del tipo de conector (feature engineering del apartado 4)
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_conector (
    conector_id  SMALLSERIAL  PRIMARY KEY,
    tipo         VARCHAR(40)  NOT NULL UNIQUE,
    id_ocm       INTEGER      UNIQUE,                    -- ConnectionTypeID de OCM
    corriente    VARCHAR(5)   CHECK (corriente IN ('AC', 'DC', 'AC/DC')),
    es_tipo2     BOOLEAN      NOT NULL DEFAULT FALSE,
    es_ccs       BOOLEAN      NOT NULL DEFAULT FALSE,
    es_chademo   BOOLEAN      NOT NULL DEFAULT FALSE,
    es_schuko    BOOLEAN      NOT NULL DEFAULT FALSE,
    es_tesla     BOOLEAN      NOT NULL DEFAULT FALSE
);
INSERT INTO dim_conector (tipo, id_ocm, corriente, es_tipo2, es_ccs, es_chademo, es_schuko, es_tesla) VALUES
 ('Tipo 2 (base)',      25,   'AC',    TRUE,  FALSE, FALSE, FALSE, FALSE),
 ('Tipo 2 (manguera)',  1036, 'AC',    TRUE,  FALSE, FALSE, FALSE, FALSE),
 ('CCS (Tipo 2)',       33,   'DC',    FALSE, TRUE,  FALSE, FALSE, FALSE),
 ('CCS (Tipo 1)',       32,   'DC',    FALSE, TRUE,  FALSE, FALSE, FALSE),
 ('CHAdeMO',            2,    'DC',    FALSE, FALSE, TRUE,  FALSE, FALSE),
 ('Schuko',             28,   'AC',    FALSE, FALSE, FALSE, TRUE,  FALSE),
 ('Tipo 1 (J1772)',     1,    'AC',    FALSE, FALSE, FALSE, FALSE, FALSE),
 ('Tesla (Model S/X)',  30,   'AC/DC', FALSE, FALSE, FALSE, FALSE, TRUE),
 ('Otro',               NULL, NULL,    FALSE, FALSE, FALSE, FALSE, FALSE);   -- tipos poco frecuentes o desconocidos

-- -------------------------------------------------------------------------------------
-- dim_rango_potencia · binning de la potencia (feature engineering del apartado 4)
-- Intervalos [kw_min, kw_max)
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_rango_potencia (
    rango_id   SMALLSERIAL   PRIMARY KEY,
    etiqueta   VARCHAR(20)   NOT NULL UNIQUE,
    kw_min     NUMERIC(6,1)  NOT NULL,
    kw_max     NUMERIC(6,1),                             -- NULL = sin límite superior
    orden      SMALLINT      NOT NULL UNIQUE,
    CHECK (kw_max IS NULL OR kw_max > kw_min)
);
INSERT INTO dim_rango_potencia (etiqueta, kw_min, kw_max, orden) VALUES
 ('Lenta',        0,    7.4,  1),
 ('Semirrápida',  7.4,  50,   2),
 ('Rápida',       50,   150,  3),
 ('Ultrarrápida', 150,  NULL, 4);

-- -------------------------------------------------------------------------------------
-- Ampliación: calidad del aire
-- -------------------------------------------------------------------------------------
CREATE TABLE dim_contaminante (
    contaminante_id  SMALLSERIAL  PRIMARY KEY,
    codigo           VARCHAR(10)  NOT NULL UNIQUE,
    codigo_eea       INTEGER      NOT NULL UNIQUE,
    unidad           VARCHAR(10)  NOT NULL DEFAULT 'µg/m³',
    limite_anual_ue  NUMERIC(5,1),                       -- Directiva 2008/50/CE
    guia_oms         NUMERIC(5,1)                        -- Guía OMS 2021
);
INSERT INTO dim_contaminante (codigo, codigo_eea, limite_anual_ue, guia_oms) VALUES
 ('NO2',   8,    40, 10),
 ('PM10',  5,    40, 15),
 ('PM2.5', 6001, 25, 5);

CREATE TABLE dim_estacion_aire (
    estacion_id   SERIAL       PRIMARY KEY,
    codigo_eea    VARCHAR(20)  NOT NULL UNIQUE,          -- p. ej. SP_03014006
    nombre        VARCHAR(100),
    tipo          VARCHAR(30),                           -- tráfico, fondo, industrial
    municipio_id  INTEGER      NOT NULL REFERENCES dim_municipio (municipio_id),
    geom          geometry(Point, 4326)
);
