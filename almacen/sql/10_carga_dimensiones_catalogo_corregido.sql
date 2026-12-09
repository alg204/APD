-- APD | Catalogos del almacen de datos
-- Reejecutable: respeta las filas existentes y no duplica catalogos.
-- Ejecutar antes de la carga de hechos.
-- Nota: ON CONFLICT DO NOTHING no actualiza filas que ya existen.

BEGIN;

-- FUENTES
INSERT INTO dw.dim_fuente (nombre)
VALUES ('DGT'), ('OCM'), ('OSM')
ON CONFLICT (nombre) DO NOTHING;

-- TIPOS DE ACCESO
INSERT INTO dw.dim_acceso (tipo, es_publico, de_pago)
VALUES
    ('Público', TRUE, FALSE),
    ('Público - requiere alta/tarjeta', TRUE, FALSE),
    ('Público - pago in situ', TRUE, TRUE),
    ('Público - requiere aviso', TRUE, FALSE),
    ('Privado - acceso restringido', FALSE, FALSE),
    ('Privado - requiere aviso', FALSE, FALSE),
    ('Privado - clientes/personal', FALSE, FALSE),
    ('Desconocido', FALSE, NULL)
ON CONFLICT DO NOTHING;

-- CONECTORES
INSERT INTO dw.dim_conector (tipo, id_ocm)
VALUES
    ('Tipo 2 (base)', 25),
    ('Tipo 2 (manguera)', 1036),
    ('CCS (Tipo 2)', 33),
    ('CCS (Tipo 1)', 32),
    ('CHAdeMO', 2),
    ('Schuko', 28),
    ('Tipo 1 (J1772)', 1),
    ('Tesla (Model S/X)', 30),
    ('Otro', NULL)
ON CONFLICT DO NOTHING;

-- RANGOS DE POTENCIA
INSERT INTO dw.dim_rango_potencia (etiqueta, kw_min, kw_max, orden)
VALUES
    ('Lenta', 0, 7.4, 1),
    ('Semirrápida', 7.4, 50, 2),
    ('Rápida', 50, 150, 3),
    ('Ultrarrápida', 150, NULL, 4)
ON CONFLICT (etiqueta) DO NOTHING;

COMMIT;
