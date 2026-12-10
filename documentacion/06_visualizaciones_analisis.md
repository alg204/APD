# 06 — Visualización y análisis de los datos

**Proyecto APD — Infraestructura de recarga y movilidad eléctrica en Alicante**  
**Fecha de obtención de resultados:** 10/12/2026

## 6.1. Objetivo

Analizar si la infraestructura pública de recarga registrada en Alicante evoluciona al ritmo del parque de vehículos eléctricos enchufables e identificar desequilibrios municipales. Se combinan análisis temporales, territoriales y de composición de la infraestructura.

## 6.2. Fuentes, metodología y reproducibilidad

Se utiliza el almacén PostgreSQL `apd_recarga`, esquema `dw`. Las consultas se ejecutan en modo de solo lectura mediante Python, psycopg2, Pandas, GeoPandas y Matplotlib. Las fuentes principales para las series temporales son DGT (parque) y Open Charge Map (OCM, red registrada).

- `dw.mv_indicadores_municipio_anio`: indicadores municipales, 2020–2025; 138 municipios por año (828 observaciones municipio-año).
- `dw.v_indicadores_provincia`: agregación provincial de los municipios incluidos.
- `dw.fact_punto_recarga` y dimensiones de acceso, potencia, conector, operador y municipio: composición y localización de los registros del almacén.
- `dw.v_red_anual`: acumulación de registros OCM públicos y operativos según la fecha disponible, sin bajas históricas.

Los valores BEV (eléctricos de batería) y PHEV (híbridos enchufables) son estimaciones derivadas del parque municipal; la variable `n_enchufables` utiliza el distintivo CERO como aproximación. Se distinguen estaciones, registros de conectores y tomas: no son unidades intercambiables.

### Indicadores

| Indicador | Definición |
|---|---|
| M8 | Potencia pública registrada en kW / (1,3 × BEV estimados + 0,8 × PHEV estimados). |
| M9 | Vehículos enchufables estimados / tomas públicas registradas; indefinido si no hay tomas. |
| M10 | Tomas públicas registradas por 10.000 habitantes. |
| M11 | Porcentaje de potencia pública correspondiente a recarga rápida según la clasificación del almacén. |
| M12 | Municipios sin tomas registradas y porcentaje de población residente en ellos. |
| M13 | Cociente entre las tasas interanuales de crecimiento de potencia pública y de vehículos enchufables. |

Los gráficos se generan en PNG y SVG; los resultados tabulares se guardan en CSV. Para reproducirlos desde PowerShell:

```powershell
cd C:\APD\visualizaciones\scripts
python generar_visualizaciones_apd.py
```

La conexión utiliza variables de entorno o credenciales solicitadas de forma interactiva. No se deben incluir contraseñas en el repositorio. El script `diagnostico_visualizaciones.sql` permite revisar la cobertura temporal y las fuentes. Los resultados dependen del estado del almacén en el momento de la ejecución.

## 6.3. Evolución temporal

### V01 — Parque eléctrico estimado

![V01. Evolución del parque eléctrico](../visualizaciones/figuras/apartado6/V01_parque.png)

| Año | BEV | PHEV | Enchufables | Tomas públicas registradas | Potencia pública (kW) |
|---:|---:|---:|---:|---:|---:|
| 2020 | 1.536 | 1.371 | 2.907 | 0 | 0 |
| 2021 | 3.029 | 2.790 | 5.819 | 0 | 0 |
| 2022 | 4.908 | 4.510 | 9.418 | 202 | 4.849,0 |
| 2023 | 7.471 | 6.924 | 14.395 | 494 | 19.087,8 |
| 2024 | 9.904 | 9.017 | 18.921 | 1.194 | 44.030,1 |
| 2025 | 15.790 | 14.100 | 29.890 | 2.010 | 71.384,9 |

El parque estimado se multiplica por 10,28 entre 2020 y 2025. En 2025 los BEV representan el 52,8 % del total estimado. Ambas categorías crecen durante todos los años analizados.

### V02 — Evolución de tomas públicas registradas

![V02. Evolución de la red](../visualizaciones/figuras/apartado6/V02_red.png)

La serie pasa de 202 tomas en 2022 a 2.010 en 2025. Los ceros de 2020 y 2021 son ausencia de registros en esta reconstrucción, no evidencia de ausencia física de infraestructura. La fecha disponible puede corresponder a registro o verificación y no necesariamente a instalación.

### V03 — Crecimiento comparado

![V03. Crecimiento comparado](../visualizaciones/figuras/apartado6/V03_crecimiento.png)

Se normalizan ambas series con base 2022 = 100, primer año con valores positivos en ambas. Entre 2022 y 2025, las tomas registradas crecen un 895,0 % y el parque estimado un 217,4 %. La potencia registrada también aumenta, desde 4,849 hasta 71,385 MW. El indicador M13, que compara tasas de potencia y parque (no de tomas), alcanza 5,56 en 2023, 4,16 en 2024 y 1,07 en 2025. El crecimiento relativo se aproxima a la paridad en el último año. La evolución observada puede reflejar tanto instalaciones como cambios de cobertura y actualización de OCM; no permite atribuir todo el crecimiento a nuevas instalaciones.

## 6.4. Distribución municipal

### V04 — Ranking de tomas públicas

![V04. Ranking municipal](../visualizaciones/figuras/apartado6/V04_ranking.png)

En 2025 destacan Alacant/Alicante (267 tomas), Finestrat (156), Elx/Elche (143), Orihuela (122) y Alcoi/Alcoy (105). Los cinco suman 793 tomas (39,5 % del total registrado). El ranking mide infraestructura absoluta, no suficiencia respecto a la demanda.

### V05 — Presión sobre la infraestructura

![V05. Vehículos por toma](../visualizaciones/figuras/apartado6/V05_deficit.png)

Entre los municipios con tomas registradas, destacan Polop (115 vehículos estimados por toma), San Miguel de Salinas (69), Monforte del Cid (64,5), el Campello (60,9), Callosa d'en Sarrià (52) y Catral (48,5). Los valores altos sugieren presión potencial, pero no prueban saturación: no se dispone de ocupación, uso efectivo ni demanda turística. Los municipios sin tomas se analizan aparte para evitar divisiones por cero.

### V06 — Localización geográfica

![V06. Mapa de infraestructura](../visualizaciones/figuras/apartado6/V06_mapa.png)

El mapa representa geometrías de registros públicos operativos del almacén sobre límites municipales. Varios conectores pueden compartir coordenadas; por ello, los símbolos no deben interpretarse como estaciones distintas. El mapa no representa exclusivamente el cierre de 2025, sino el contenido disponible al ejecutar el script. Sirve como apoyo territorial, no como análisis de distancias de acceso. Su legibilidad puede mejorarse en la memoria mediante una figura de mayor tamaño.

## 6.5. Composición de la infraestructura

Los tres gráficos siguientes contabilizan los 1.324 registros de `fact_punto_recarga` sin aplicar el filtro temporal de la serie histórica ni el filtro de acceso público y operatividad del mapa.

### V07 — Rangos de potencia

![V07. Rangos de potencia](../visualizaciones/figuras/apartado6/V07.png)

| Rango | Registros | Porcentaje |
|---|---:|---:|
| Semirrápida | 762 | 57,55 % |
| Rápida | 384 | 29,00 % |
| Lenta | 117 | 8,84 % |
| Ultrarrápida | 61 | 4,61 % |

Predomina la categoría semirrápida. Rápida y ultrarrápida suman 445 registros (33,61 %). Los porcentajes se refieren a registros, no a potencia instalada ni a estaciones.

### V08 — Tipos de conector

![V08. Tipos de conector](../visualizaciones/figuras/apartado6/V08.png)

Tipo 2 (base) es la categoría más frecuente (630 registros; 47,58 %), seguida de CCS (Tipo 2), con 308 (23,26 %), Tipo 2 (manguera), con 157, y CHAdeMO, con 151. La distribución permite describir la diversidad tecnológica registrada, sin inferir compatibilidad efectiva de todos los vehículos.

### V09 — Operadores

![V09. Operadores](../visualizaciones/figuras/apartado6/V09.png)

Iberdrola | BP Pulse (ES) encabeza el recuento con 457 registros (34,52 %). Le siguen la categoría Business Owner at Location (138), Repsol - Ibil (ES) (107) y Endesa (97). Hay 87 registros bajo OCM - Operador desconocido. Las categorías genéricas y desconocidas impiden interpretar este ranking como cuota de mercado. El gráfico muestra hasta las 15 categorías principales.

## 6.6. Relación entre demanda y cobertura

### V10 — Vehículos y tomas por municipio

![V10. Relación entre vehículos y recarga](../visualizaciones/figuras/apartado6/V10_relacion.png)

La correlación lineal de Pearson entre vehículos enchufables estimados y tomas públicas registradas en los 138 municipios en 2025 es aproximadamente 0,907 (cálculo sobre `municipios.csv`). Existe una asociación positiva fuerte, que no implica causalidad ni cobertura suficiente. Los tamaños municipales y otros factores pueden explicar parte de la asociación.

### V11 — Indicador orientativo AFIR

![V11. Indicador AFIR](../visualizaciones/figuras/apartado6/V11_afir.png)

| Año | Ratio provincial M8 |
|---:|---:|
| 2020 | 0,00 |
| 2021 | 0,00 |
| 2022 | 0,49 |
| 2023 | 1,25 |
| 2024 | 2,19 |
| 2025 | 2,24 |

El indicador supera la referencia analítica de 1 desde 2023 y alcanza 2,24 en 2025. Es una aproximación basada en potencia registrada y parque estimado. No acredita cumplimiento jurídico del reglamento AFIR ni suficiencia de la infraestructura en cada municipio. Los ceros iniciales reflejan las limitaciones de la serie.

### V12 — Municipios sin tomas registradas

![V12. Municipios sin recarga registrada](../visualizaciones/figuras/apartado6/V12_sin_recarga.png)

En 2025 hay 43 de los 138 municipios analizados sin tomas públicas registradas (31,16 %). En ellos residen 35.186 habitantes (1,74 % de la población analizada) y se estiman 794 vehículos enchufables. Destacan Benidoleig (222 vehículos), Busot (91), Tibi (49), la Romana (48), Formentera del Segura (37) y Jacarilla (37). La ausencia de registro no demuestra ausencia real de recarga. Estos municipios son candidatos a comprobación adicional con otras fuentes.

## 6.7. Limitaciones metodológicas

- La serie histórica solo emplea OCM, acumula registros sin bajas y usa la fecha disponible; no reconstruye de forma fiable la red realmente operativa de cada año.
- El parque BEV/PHEV es estimado y el distintivo CERO se emplea como aproximación. No se presentan estas cifras como censos exactos.
- Se excluyen tres municipios por las incidencias de carga ya documentadas y aceptadas por la profesora; los totales provinciales se refieren a los municipios incluidos.
- La composición actual del almacén, las tomas históricas y las estaciones físicas tienen distinta granularidad. No deben compararse directamente los 1.324 registros del hecho con las 2.010 tomas de 2025.
- Los indicadores no incluyen ocupación, desplazamientos intermunicipales, demanda turística ni acceso a recarga privada.
- La deduplicación exacta no garantiza la eliminación de coincidencias aproximadas entre fuentes. Los resultados dependen de la cobertura y calidad del almacén.
- El análisis territorial es descriptivo. No permite estimar causalidad ni certificar cumplimiento normativo.

## 6.8. Conclusiones

Para el intervalo comparable 2022–2025, la infraestructura pública registrada en OCM aumenta proporcionalmente más que el parque enchufable estimado en los municipios incluidos. El indicador provincial de potencia por vehículo mejora, aunque la tasa de crecimiento relativo de potencia se acerca a la del parque en 2025.

Esta mejora agregada no elimina los desequilibrios municipales: algunos municipios presentan ratios elevados de vehículos por toma y otros carecen de tomas registradas. Los casos de Polop y Benidoleig ilustran dos situaciones distintas (presión potencial sobre una red existente y ausencia de cobertura registrada).

En consecuencia, los resultados respaldan una mejora de la cobertura registrada, no una demostración de que la infraestructura real haya crecido al mismo ritmo ni de que satisfaga toda la demanda. Para confirmar esas conclusiones serían necesarias series de instalación y baja verificadas, mayor cobertura de fuentes y medidas de utilización efectiva.

## 6.9. Evidencias y archivos

- `visualizaciones/scripts/generar_visualizaciones_apd.py`: generación reproducible.
- `visualizaciones/scripts/diagnostico_visualizaciones.sql`: consultas de diagnóstico.
- `visualizaciones/figuras/apartado6/`: 12 figuras, en PNG y SVG (24 archivos).
- `visualizaciones/resultados/apartado6/`: `provincia.csv`, `municipios.csv`, `municipios_sin_recarga.csv`, `V07.csv`, `V08.csv`, `V09.csv`.
- `almacen/sql/05_vistas.sql`: definición de los indicadores del almacén.

Se conservan las visualizaciones anteriores del proyecto. La correspondencia con los requisitos formales del apartado 6 queda pendiente de contrastar con el enunciado oficial.
