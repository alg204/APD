"""
Gráfico de la evolución de los puntos de recarga registrados en Open Charge Map (OCM)
en la provincia de Alicante, acumulados por año de alta.

Entrada:  puntos_recarga_alicante.csv  (exportación de OCM)
Salida:   graficar_evolucion_puntos_alicante.svg (y .png)

Uso:
  python graficar_evolucion_puntos_alicante.py puntos_recarga_alicante.csv

Requisitos: pip install pandas matplotlib

Aviso para la memoria: DateCreated es la fecha en que el punto se dio de alta en OCM, no la
fecha de instalación. El salto de 2022 puede deberse a una carga masiva de datos en OCM. El
gráfico mide puntos REGISTRADOS en OCM, no la evolución real de la red.
"""
import sys

import matplotlib.pyplot as plt
import pandas as pd


def main(ruta_csv, salida="graficar_evolucion_puntos_alicante"):
    df = pd.read_csv(ruta_csv, encoding="utf-8-sig")
    df["anio"] = pd.to_datetime(df["DateCreated"], utc=True, errors="coerce").dt.year
    sin_puntos = int(df["NumberOfPoints"].isna().sum())

    por_anio = (df.groupby("anio")
                  .agg(estaciones=("ID", "count"), puntos=("NumberOfPoints", "sum"))
                  .astype(int))
    acum = por_anio.cumsum()

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(por_anio.index, por_anio["puntos"], color="#B3B9CF", label="Puntos dados de alta en el año")
    ax.plot(acum.index, acum["puntos"], color="#2543C4", marker="o", linewidth=2.2,
            label="Puntos acumulados")
    for x, y in acum["puntos"].items():
        ax.annotate(f"{y:,}".replace(",", "."), (x, y), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=9, color="#161A2C")
    ax.set_title("Puntos de recarga registrados en Open Charge Map · provincia de Alicante",
                 loc="left", fontsize=12, fontweight="bold")
    ax.set_xlabel("Año de alta en OCM (DateCreated)")
    ax.set_ylabel("Puntos de recarga")
    ax.set_xticks(por_anio.index)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#D6D9E4", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left")
    fig.text(0.01, 0.01,
             f"Fuente: Open Charge Map (CC BY 4.0). {len(df)} estaciones, "
             f"{int(acum['puntos'].iloc[-1]):,} puntos; {sin_puntos} estaciones sin NumberOfPoints. ".replace(",", ".")
             + "La fecha es la de alta en OCM, no la de instalación.",
             fontsize=8, color="#586079")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(f"{salida}.svg")
    fig.savefig(f"{salida}.png", dpi=150)
    print(por_anio.assign(acumulado=acum["puntos"]).to_string())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Uso: python graficar_evolucion_puntos_alicante.py puntos_recarga_alicante.csv")
    main(sys.argv[1])
