-- =====================================================================================
-- 05_vistas.sql · Vistas de indicadores (métricas M8–M13)
--
-- Los indicadores no se guardan como hechos: se calculan uniendo los dos hechos principales
-- por municipio y año. La vista materializada se refresca al final del job de Pentaho:
--   REFRESH MATERIALIZED VIEW dw.mv_indicadores_municipio_anio;
--
-- Fuente principal de la red: Open Charge Map (es la que tiene histórico). Cuando haya
-- capturas del XML de la DGT, se cambia en v_red_anual (una sola línea) o se compara.
-- =====================================================================================
SET search_path TO dw, public;

-- -------------------------------------------------------------------------------------
-- v_red_anual · red pública operativa acumulada a 31/12 de cada año, por municipio
-- -------------------------------------------------------------------------------------
CREATE VIEW v_red_anual AS
WITH anios AS (
    SELECT fecha_id, anio FROM dim_tiempo WHERE es_fin_anio
)
SELECT a.anio,
       a.fecha_id,
       f.municipio_id,
       count(DISTINCT f.id_origen)                               AS n_estaciones,
       sum(f.num_tomas)                                          AS n_tomas,
       sum(f.potencia_total_kw)                                  AS kw_publicos,
       sum(f.potencia_total_kw) FILTER (WHERE f.es_rapido)       AS kw_rapidos
FROM anios a
JOIN fact_punto_recarga f ON f.fecha_id <= a.fecha_id      -- OCM: altas acumuladas (sin bajas)
JOIN dim_fuente  s  ON s.fuente_id = f.fuente_id AND s.nombre = 'OCM'
JOIN dim_acceso  ac ON ac.acceso_id = f.acceso_id AND ac.es_publico
WHERE f.es_operativo
GROUP BY a.anio, a.fecha_id, f.municipio_id;
COMMENT ON VIEW v_red_anual IS 'Red pública operativa acumulada a 31/12 por municipio. Fuente: OCM (altas, sin bajas: es un máximo)';

-- -------------------------------------------------------------------------------------
-- mv_indicadores_municipio_anio · M8–M12 por municipio y año
-- -------------------------------------------------------------------------------------
CREATE MATERIALIZED VIEW mv_indicadores_municipio_anio AS
SELECT m.municipio_id,
       m.cod_ine,
       m.nombre                                                    AS municipio,
       t.anio,
       p.poblacion,
       p.n_distintivo_cero                                         AS n_enchufables,
       p.bev_estimado,
       p.phev_estimado,
       coalesce(r.n_estaciones, 0)                                 AS n_estaciones_publicas,
       coalesce(r.n_tomas, 0)                                      AS n_puntos_publicos,
       coalesce(r.kw_publicos, 0)                                  AS kw_publicos,
       -- M8 · ratio AFIR municipal: kW públicos / (1,3 kW × BEV + 0,8 kW × PHEV)
       round(coalesce(r.kw_publicos, 0)
             / nullif(1.3 * p.bev_estimado + 0.8 * p.phev_estimado, 0), 2)       AS ratio_afir,
       -- M9 · vehículos enchufables por punto público
       round(p.n_distintivo_cero::numeric / nullif(r.n_tomas, 0), 1)              AS ve_por_punto,
       -- M10 · puntos públicos por 10.000 habitantes
       round(10000.0 * coalesce(r.n_tomas, 0) / nullif(p.poblacion, 0), 1)      AS puntos_10k_hab,
       -- M11 · peso de la recarga rápida (≥ 50 kW) en la potencia pública
       round(100.0 * coalesce(r.kw_rapidos, 0) / nullif(r.kw_publicos, 0), 1)   AS pct_kw_rapida,
       -- M12 · municipio sin ningún punto público
       coalesce(r.n_tomas, 0) = 0                                  AS sin_recarga
FROM fact_parque_municipio p
JOIN dim_tiempo    t ON t.fecha_id = p.fecha_id
JOIN dim_municipio m ON m.municipio_id = p.municipio_id AND NOT m.es_sin_especificar
LEFT JOIN v_red_anual r ON r.municipio_id = p.municipio_id AND r.fecha_id = p.fecha_id
WITH NO DATA;

CREATE UNIQUE INDEX ux_mv_indicadores ON mv_indicadores_municipio_anio (municipio_id, anio);
COMMENT ON MATERIALIZED VIEW mv_indicadores_municipio_anio IS 'Indicadores M8–M12 por municipio y año (excluye 03000 sin especificar)';

-- -------------------------------------------------------------------------------------
-- v_indicadores_provincia · totales provinciales, M12 en población y M13 (crecimiento relativo)
-- -------------------------------------------------------------------------------------
CREATE VIEW v_indicadores_provincia AS
WITH prov AS (
    SELECT anio,
           sum(poblacion)                                        AS poblacion,
           sum(n_enchufables)                                    AS n_enchufables,
           sum(n_puntos_publicos)                                AS n_puntos_publicos,
           sum(kw_publicos)                                      AS kw_publicos,
           count(*) FILTER (WHERE sin_recarga)                   AS municipios_sin_recarga,
           sum(poblacion) FILTER (WHERE sin_recarga)             AS poblacion_sin_recarga,
           round(sum(kw_publicos)
                 / nullif(sum(1.3 * bev_estimado + 0.8 * phev_estimado), 0), 2) AS ratio_afir
    FROM mv_indicadores_municipio_anio
    GROUP BY anio
)
SELECT anio, poblacion, n_enchufables, n_puntos_publicos, kw_publicos, ratio_afir,
       municipios_sin_recarga,
       round(100.0 * poblacion_sin_recarga / nullif(poblacion, 0), 2)           AS pct_poblacion_sin_recarga,
       round(100.0 * (kw_publicos / nullif(lag(kw_publicos) OVER w, 0) - 1), 1) AS var_kw_pct,
       round(100.0 * (n_enchufables::numeric / nullif(lag(n_enchufables) OVER w, 0) - 1), 1) AS var_enchufables_pct,
       -- M13 · ritmo de crecimiento relativo: > 1 = la red crece más deprisa que el parque
       round((kw_publicos / nullif(lag(kw_publicos) OVER w, 0) - 1)
             / nullif(n_enchufables::numeric / nullif(lag(n_enchufables) OVER w, 0) - 1, 0), 2) AS m13_crecimiento_relativo
FROM prov
WINDOW w AS (ORDER BY anio);
COMMENT ON VIEW v_indicadores_provincia IS 'Totales de la provincia por año, % de población sin recarga (M12) y M13';
