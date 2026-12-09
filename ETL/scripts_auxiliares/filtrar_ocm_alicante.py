"""
Filtra las estaciones de la provincia de Alicante a partir del CSV de Open Charge Map de toda
España y las ordena por fecha de alta. Sustituye a import_kagglehub.py.

Criterio: código postal que empieza por 03, o mención a Alicante/Alacant en la dirección.
(El cruce espacial posterior, en limpiar_ocm.py o PostGIS, descarta los falsos positivos:
por ejemplo, una estación de Torrent (Valencia) que pasa este filtro.)

Uso:
  python filtrar_ocm_alicante.py puntos_recarga_espana.csv puntos_recarga_alicante.csv

Requisitos: pip install pandas
"""
import ast
import sys

import pandas as pd


def direccion(txt):
    try:
        return ast.literal_eval(txt) if isinstance(txt, str) else {}
    except (ValueError, SyntaxError):
        return {}


def main(entrada, salida):
    df = pd.read_csv(entrada, encoding="utf-8-sig")
    addr = df["AddressInfo"].map(direccion)
    cp = addr.map(lambda d: str(d.get("Postcode") or "").strip())
    texto = addr.map(lambda d: " ".join(str(d.get(k) or "") for k in
                                        ("Town", "StateOrProvince", "AddressLine1", "AddressLine2")))
    es_alicante = cp.str.match(r"^03\d{3}$") | texto.str.contains(r"Alicante|Alacant", case=False)
    out = df[es_alicante].copy()
    out["_fecha"] = pd.to_datetime(out["DateCreated"], utc=True, errors="coerce")
    out = out.sort_values("_fecha").drop(columns="_fecha")
    out.to_csv(salida, index=False, encoding="utf-8-sig")
    print(f"{len(df)} estaciones en España -> {len(out)} en Alicante "
          f"({int(cp[es_alicante].str.startswith('03').sum())} por CP 03xxx)")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Uso: python filtrar_ocm_alicante.py puntos_recarga_espana.csv puntos_recarga_alicante.csv")
    main(sys.argv[1], sys.argv[2])
