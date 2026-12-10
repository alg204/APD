-- Diagnóstico de cobertura previo al apartado 6. Solo lectura.
SELECT anio, poblacion, n_enchufables, n_puntos_publicos, kw_publicos,
       ratio_afir, municipios_sin_recarga, var_kw_pct, var_enchufables_pct,
       m13_crecimiento_relativo
FROM dw.v_indicadores_provincia WHERE anio BETWEEN 2020 AND 2025 ORDER BY anio;

SELECT s.nombre AS fuente, count(*) AS hechos,
       count(DISTINCT f.id_origen) AS estaciones_identificadas,
       count(*) FILTER (WHERE a.es_publico AND f.es_operativo) AS hechos_publicos_operativos,
       min(t.fecha) AS primera_fecha, max(t.fecha) AS ultima_fecha
FROM dw.fact_punto_recarga f
JOIN dw.dim_fuente s USING (fuente_id)
LEFT JOIN dw.dim_tiempo t USING (fecha_id)
LEFT JOIN dw.dim_acceso a USING (acceso_id)
GROUP BY s.nombre ORDER BY s.nombre;

SELECT anio, count(*) AS municipios, sum(bev_estimado) AS bev,
       sum(phev_estimado) AS phev, sum(n_enchufables) AS enchufables,
       count(*) FILTER (WHERE sin_recarga) AS municipios_sin_recarga_registrada
FROM dw.mv_indicadores_municipio_anio WHERE anio BETWEEN 2020 AND 2025
GROUP BY anio ORDER BY anio;

SELECT t.anio, count(*) AS hechos_ocm, count(DISTINCT f.id_origen) AS estaciones,
       count(*) FILTER (WHERE a.es_publico AND f.es_operativo) AS hechos_publicos_operativos
FROM dw.fact_punto_recarga f JOIN dw.dim_tiempo t USING (fecha_id)
JOIN dw.dim_fuente s USING (fuente_id) JOIN dw.dim_acceso a USING (acceso_id)
WHERE s.nombre='OCM' GROUP BY t.anio ORDER BY t.anio;
