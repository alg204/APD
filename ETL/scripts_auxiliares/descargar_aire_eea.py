"""
Descarga de calidad del aire (NO2, PM10, PM2.5) de la provincia de Alicante desde el
Air Quality Download Service de la Agencia Europea de Medio Ambiente (EEA) y cruce con la red
de recarga de Open Charge Map.

Fuente: https://eeadmz1-downloads-api-appservice.azurewebsites.net (API, sin clave)
  - dataset 2 = datos validados (E1a), 2013 hasta el último año cerrado
  - dataset 1 = datos recientes sin validar (E2a, "up to date"); se usan solo para las fechas
                posteriores a los validados de cada estación
Los identificadores de estación de España son SP_<cod_ine><nº estación>, p. ej. SP_03014006 =
Alicante (03014), así que el municipio se obtiene del propio identificador.

Salida (carpeta salida/):
  - aire_horario_alicante.parquet       datos horarios brutos combinados
  - aire_mensual_estacion.csv           media mensual por estación y contaminante (+ cobertura)
  - aire_anual_municipio.csv            media anual por municipio y contaminante (+ superaciones)
  - integracion_anual_recarga_aire.csv  red de recarga (OCM) + aire, por municipio y año
                                        (solo si existe salida/ocm_estaciones.csv)

Uso:
  python descargar_aire_eea.py                 # 2017 hasta hoy
  python descargar_aire_eea.py --desde 2013

Requisitos: pip install pandas pyarrow requests
"""
import argparse
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

API = "https://eeadmz1-downloads-api-appservice.azurewebsites.net"
CONTAMINANTES = {  # código EEA -> nombre
    8: "NO2",
    5: "PM10",
    6001: "PM2.5",
}
URI = "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/{}"
PROVINCIA = "03"  # Alicante
CRUDOS = Path("datos_brutos_eea")
SALIDA = Path("salida")

# Valores límite (Directiva 2008/50/CE, transpuesta por el RD 102/2011)
LIMITE_ANUAL = {"NO2": 40, "PM10": 40, "PM2.5": 25}  # µg/m³
# Guía OMS 2021, como referencia más exigente
GUIA_OMS = {"NO2": 10, "PM10": 15, "PM2.5": 5}


def urls_parquet(dataset, desde, hasta):
    cuerpo = {
        "countries": ["ES"],
        "cities": [],  # sin filtro de ciudad: con él se pierden estaciones rurales
        "pollutants": [URI.format(c) for c in CONTAMINANTES],
        "dataset": dataset,
        "source": "API",
        "dateTimeStart": f"{desde}T00:00:00Z",
        "dateTimeEnd": f"{hasta}T23:59:59Z",
        "aggregationType": "hour",
    }
    r = requests.post(f"{API}/ParquetFile/urls", json=cuerpo, timeout=120)
    r.raise_for_status()
    urls = [l.strip() for l in r.text.splitlines() if l.startswith("http")]
    return [u for u in urls if re.search(rf"/SP_{PROVINCIA}\d{{6}}_", u)]


def descargar(url, carpeta):
    destino = carpeta / url.rsplit("/", 1)[-1]
    if destino.exists() and destino.stat().st_size > 0:
        return destino
    for intento in range(3):
        try:
            r = requests.get(url, timeout=300)
            r.raise_for_status()
            destino.write_bytes(r.content)
            return destino
        except requests.RequestException as e:
            print(f"   reintento {intento + 1} ({e})")
            time.sleep(5)
    print(f"   ERROR: no se pudo descargar {url}")
    return None


def col(df, nombre):
    """Busca una columna sin distinguir mayúsculas (los esquemas de la EEA han variado)."""
    for c in df.columns:
        if c.lower() == nombre.lower():
            return c
    raise KeyError(f"No encuentro la columna {nombre}. Columnas: {list(df.columns)}")


def leer(ruta, origen):
    df = pd.read_parquet(ruta)
    out = pd.DataFrame({
        "samplingpoint": df[col(df, "Samplingpoint")].astype(str),
        # puede venir como número (8) o como URI (.../pollutant/8): se toma el número final
        "cod_contaminante": pd.to_numeric(
            df[col(df, "Pollutant")].astype(str).str.extract(r"(\d+)$")[0], errors="coerce"),
        "inicio": pd.to_datetime(df[col(df, "Start")], errors="coerce"),
        "valor": pd.to_numeric(df[col(df, "Value")], errors="coerce"),
        "unidad": df[col(df, "Unit")].astype(str),
        "validez": pd.to_numeric(df[col(df, "Validity")], errors="coerce"),
    })
    out["origen"] = origen
    return out


def main(desde, hasta):
    SALIDA.mkdir(exist_ok=True)
    frames = []
    for dataset, origen in [(2, "validado"), (1, "sin_validar")]:
        carpeta = CRUDOS / origen
        carpeta.mkdir(parents=True, exist_ok=True)
        urls = urls_parquet(dataset, desde, hasta)
        print(f"Dataset {dataset} ({origen}): {len(urls)} ficheros de la provincia")
        for i, url in enumerate(urls, 1):
            print(f"  [{i}/{len(urls)}] {url.rsplit('/', 1)[-1]}")
            ruta = descargar(url, carpeta)
            if ruta:
                frames.append(leer(ruta, origen))

    df = pd.concat(frames, ignore_index=True)
    print(f"\nRegistros horarios descargados: {len(df):,}")

    # --- Limpieza ---------------------------------------------------------------------------
    df = df[df["cod_contaminante"].isin(CONTAMINANTES)]
    df["contaminante"] = df["cod_contaminante"].map(CONTAMINANTES)
    df = df[(df["inicio"] >= desde) & (df["inicio"] <= f"{hasta} 23:59")]
    n_antes = len(df)
    df = df[(df["validez"] > 0) & df["valor"].notna() & (df["valor"] >= 0)]  # validez <= 0 = no válido
    print(f"Descartados por validez o valor nulo/negativo: {n_antes - len(df):,}")

    df["estacion"] = df["samplingpoint"].str.extract(r"SP_(\d{8})")[0]
    df["cod_ine"] = df["estacion"].str[:5]
    # Prioridad a los datos validados: se quitan los no validados que solapen
    df = (df.sort_values("origen")  # "sin_validar" < "validado" alfabéticamente
            .drop_duplicates(["estacion", "contaminante", "inicio"], keep="last"))
    df.to_parquet(SALIDA / "aire_horario_alicante.parquet", index=False)

    # --- Agregado mensual por estación --------------------------------------------------------
    df["mes"] = df["inicio"].dt.to_period("M")
    mensual = (df.groupby(["cod_ine", "estacion", "contaminante", "mes"])
                 .agg(media_ugm3=("valor", "mean"), horas_validas=("valor", "size"))
                 .reset_index())
    mensual["cobertura_%"] = (100 * mensual["horas_validas"]
                              / (mensual["mes"].dt.days_in_month * 24)).round(1)
    mensual["media_ugm3"] = mensual["media_ugm3"].round(1)
    mensual["mes"] = mensual["mes"].astype(str)
    mensual.to_csv(SALIDA / "aire_mensual_estacion.csv", index=False, encoding="utf-8-sig")

    # --- Agregado anual por municipio ----------------------------------------------------------
    df["anio"] = df["inicio"].dt.year
    anual_est = (df.groupby(["cod_ine", "estacion", "contaminante", "anio"])
                   .agg(media=("valor", "mean"), horas=("valor", "size"))
                   .reset_index())
    horas_anio = anual_est["anio"].map(lambda a: 8784 if pd.Timestamp(a, 1, 1).is_leap_year else 8760)
    anual_est["cobertura_%"] = 100 * anual_est["horas"] / horas_anio
    # Criterio de la Directiva para medias anuales: al menos 90 % de datos válidos. Se relaja
    # al 75 % y se marca, para no perder demasiados años; el año en curso queda marcado.
    anual_est["anio_completo"] = anual_est["cobertura_%"] >= 90
    anual_est = anual_est[anual_est["cobertura_%"] >= 75]

    # Superaciones del valor límite horario de NO2 (200 µg/m³) y diario de PM10 (50 µg/m³)
    no2_sup = (df[(df.contaminante == "NO2") & (df.valor > 200)]
               .groupby(["estacion", "anio"]).size().rename("horas_no2_>200"))
    pm10_dia = (df[df.contaminante == "PM10"]
                .groupby(["estacion", df["inicio"].dt.date]).valor.mean().reset_index())
    pm10_dia["anio"] = pd.to_datetime(pm10_dia["inicio"]).dt.year
    pm10_sup = (pm10_dia[pm10_dia.valor > 50].groupby(["estacion", "anio"]).size()
                .rename("dias_pm10_>50"))

    anual = (anual_est.groupby(["cod_ine", "contaminante", "anio"])
                      .agg(media_ugm3=("media", "mean"), n_estaciones=("estacion", "nunique"),
                           cobertura_media_pct=("cobertura_%", "mean"),
                           todas_completas=("anio_completo", "all"))
                      .reset_index())
    anual["media_ugm3"] = anual["media_ugm3"].round(1)
    anual["cobertura_media_pct"] = anual["cobertura_media_pct"].round(1)
    anual["supera_limite_UE"] = anual.apply(lambda r: r.media_ugm3 > LIMITE_ANUAL[r.contaminante], axis=1)
    anual["supera_guia_OMS"] = anual.apply(lambda r: r.media_ugm3 > GUIA_OMS[r.contaminante], axis=1)
    sup = (pd.concat([no2_sup, pm10_sup], axis=1).reset_index()
             .assign(cod_ine=lambda d: d["estacion"].str[:5])
             .groupby(["cod_ine", "anio"])[["horas_no2_>200", "dias_pm10_>50"]].sum().reset_index())
    anual = anual.merge(sup, on=["cod_ine", "anio"], how="left")
    anual[["horas_no2_>200", "dias_pm10_>50"]] = anual[["horas_no2_>200", "dias_pm10_>50"]].fillna(0).astype(int)
    anual.to_csv(SALIDA / "aire_anual_municipio.csv", index=False, encoding="utf-8-sig")

    piv = anual.pivot_table(index=["cod_ine", "contaminante"], columns="anio", values="media_ugm3")
    print("\nMedia anual (µg/m³) por municipio y contaminante:")
    print(piv.round(1).to_string())

    # --- Integración con la red de recarga (OCM) -----------------------------------------------
    ocm_path = SALIDA / "ocm_estaciones.csv"
    if ocm_path.exists():
        ocm = pd.read_csv(ocm_path, dtype={"cod_ine": str})
        ocm = ocm[ocm["acceso_publico"] & ocm["operativo"] & ~ocm["fuera_provincia"]]
        ocm["anio"] = pd.to_datetime(ocm["fecha_alta"], utc=True).dt.year
        anios = range(int(desde[:4]), datetime.now(timezone.utc).year + 1)
        red = []
        for a in anios:  # situación acumulada a 31 de diciembre de cada año
            g = ocm[ocm["anio"] <= a].groupby("cod_ine").agg(
                estaciones_acum=("id_estacion", "count"),
                kw_acum=("potencia_total_kw", "sum"),
                kw_rapida_acum=("potencia_total_kw", lambda s: s[ocm.loc[s.index, "recarga_rapida"]].sum()))
            red.append(g.assign(anio=a).reset_index())
        red = pd.concat(red)
        aire_w = anual.pivot_table(index=["cod_ine", "anio"], columns="contaminante",
                                   values="media_ugm3").add_prefix("media_").reset_index()
        integ = aire_w.merge(red, on=["cod_ine", "anio"], how="left").fillna(
            {"estaciones_acum": 0, "kw_acum": 0, "kw_rapida_acum": 0})
        integ["estaciones_acum"] = integ["estaciones_acum"].astype(int)
        integ[["kw_acum", "kw_rapida_acum"]] = integ[["kw_acum", "kw_rapida_acum"]].round(1)
        integ = integ.sort_values(["cod_ine", "anio"])
        integ.to_csv(SALIDA / "integracion_anual_recarga_aire.csv", index=False, encoding="utf-8-sig")
        print(f"\nIntegración guardada: {len(integ)} filas (municipio con estación de aire x año)")
        if integ["media_NO2"].notna().sum() > 3:
            r = integ[["media_NO2", "kw_acum"]].corr(method="spearman").iloc[0, 1]
            print(f"Correlación de Spearman NO2 vs kW de recarga acumulados: {r:.2f} "
                  "(descriptiva; no implica causalidad)")
    else:
        print("\n(No se encontró salida/ocm_estaciones.csv: ejecuta antes limpiar_ocm.py para integrar)")

    print(f"\nFicheros en {SALIDA.resolve()}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--desde", default="2017", help="Año inicial (por defecto 2017, primer alta en OCM)")
    p.add_argument("--hasta", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    a = p.parse_args()
    desde = f"{a.desde}-01-01" if len(a.desde) == 4 else a.desde
    main(desde, a.hasta)
