-- APD | Carga de 46 operadores OCM
-- Preserva el operador tecnico preexistente "Desconocido".
-- Reejecutable mediante ON CONFLICT (id_ocm).
-- Ejecutar antes de la carga de hechos OCM.

BEGIN;

INSERT INTO dw.dim_operador (
    id_ocm,
    nombre_original,
    nombre_normalizado
)
VALUES
    (1, '(Unknown Operator)', 'OCM - Operador desconocido'),
    (23, 'Tesla (Tesla-only charging)', 'Tesla (Tesla-only charging)'),
    (38, 'Lidl', 'Lidl'),
    (45, '(Business Owner at Location)', '(Business Owner at Location)'),
    (91, 'Repsol - Ibil (ES)', 'Repsol - Ibil (ES)'),
    (103, 'Allego BV', 'Allego BV'),
    (207, 'Endesa', 'Endesa'),
    (2247, 'Iberdrola | BP Pulse (ES)', 'Iberdrola | BP Pulse (ES)'),
    (3275, 'Renault', 'Renault'),
    (3276, 'EDP', 'EDP'),
    (3279, 'Fenie Energía (Spain)', 'Fenie Energía (Spain)'),
    (3299, 'Ionity', 'Ionity'),
    (3324, 'Zunder', 'Zunder'),
    (3371, 'Wenea', 'Wenea'),
    (3377, 'eTecnic', 'eTecnic'),
    (3401, 'Electromaps', 'Electromaps'),
    (3459, 'ACCIONA - Cargacoches', 'ACCIONA - Cargacoches'),
    (3464, 'ALDI SÜD (DE)', 'ALDI SÜD (DE)'),
    (3489, 'Electra', 'Electra'),
    (3499, 'Mercadona', 'Mercadona'),
    (3523, 'Porsche Smart Mobility GmbH', 'Porsche Smart Mobility GmbH'),
    (3534, 'Tesla (including non-tesla)', 'Tesla (including non-tesla)'),
    (3550, 'PowerDot (Es)', 'PowerDot (Es)'),
    (3552, 'BarterGo (ES)', 'BarterGo (ES)'),
    (3556, 'Place To Plug', 'Place To Plug'),
    (3557, 'GALP Electric', 'GALP Electric'),
    (3558, 'Nissan (ES) Dealer Network', 'Nissan (ES) Dealer Network'),
    (3571, 'TotalEnergies (ES)', 'TotalEnergies (ES)'),
    (3583, 'Eranovum (ES)', 'Eranovum (ES)'),
    (3584, 'Moeve (ES)', 'Moeve (ES)'),
    (3586, 'POWY', 'POWY'),
    (3588, 'Atlante', 'Atlante'),
    (3589, 'Yawatt (Es)', 'Yawatt (Es)'),
    (3632, 'PowerGo', 'PowerGo'),
    (3732, 'GSS Power (ES)', 'GSS Power (ES)'),
    (3750, 'Plenergy (ES)', 'Plenergy (ES)'),
    (3786, 'Umbrella eMobility (ES)', 'Umbrella eMobility (ES)'),
    (3798, 'REMO Mobility (ES)', 'REMO Mobility (ES)'),
    (3809, 'Qwello', 'Qwello'),
    (3816, 'ChargeGuru', 'ChargeGuru'),
    (3889, 'emovili Fast (ES)', 'emovili Fast (ES)'),
    (3955, 'Pavapark (ES)', 'Pavapark (ES)'),
    (3956, 'AENA EV (ES)', 'AENA EV (ES)'),
    (3960, 'Carrefour (ES)', 'Carrefour (ES)'),
    (3975, 'Interparking (ES)', 'Interparking (ES)'),
    (4028, 'Telpark (ES)', 'Telpark (ES)')
ON CONFLICT (id_ocm)
DO UPDATE SET
    nombre_original = EXCLUDED.nombre_original,
    nombre_normalizado = EXCLUDED.nombre_normalizado;

COMMIT;
