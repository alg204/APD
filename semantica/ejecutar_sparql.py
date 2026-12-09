
from pathlib import Path
from datetime import datetime
import argparse
import re
import sys

from rdflib import Graph

BASE_DIR = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(
        description="Consultas SPARQL del proyecto APD"
    )

    parser.add_argument(
        "archivos",
        nargs="*",
        default=["prueba_rdf.ttl"],
        help="Archivos RDF de entrada"
    )

    parser.add_argument(
        "--salida",
        default="resultados_sparql.txt",
        help="Archivo del informe"
    )

    args = parser.parse_args()

    try:
        # 1. Cargar el grafo RDF
        grafo = Graph()

        for archivo in args.archivos:
            ruta = BASE_DIR / archivo

            if not ruta.is_file():
                raise FileNotFoundError(
                    f"No existe el archivo: {ruta}"
                )

            grafo.parse(str(ruta))
            print(f"Archivo cargado: {ruta.name}")

        if len(grafo) == 0:
            raise ValueError("El grafo RDF esta vacio.")

        # 2. Leer las consultas SPARQL
        ruta_consultas = BASE_DIR / "consultas_validacion.sparql"

        contenido = ruta_consultas.read_text(
            encoding="utf-8-sig"
        )

        bloques = re.split(
            r"(?m)^# CONSULTA (\d+) - (.+)$",
            contenido
        )

        if len(bloques) < 4:
            raise ValueError("No se encontraron consultas SPARQL.")

        # 3. Preparar el informe
        informe = [
            "=" * 60,
            "PROYECTO APD - CONSULTAS SPARQL",
            "=" * 60,
            f"Fecha: {datetime.now():%Y-%m-%d %H:%M:%S}",
            f"Archivos: {', '.join(args.archivos)}",
            f"Tripletas cargadas: {len(grafo)}",
            ""
        ]

        correctas = 0
        errores = 0

        # 4. Ejecutar cada consulta
        for i in range(1, len(bloques), 3):
            numero = bloques[i]
            titulo = bloques[i + 1]
            consulta = bloques[i + 2].strip()

            informe.extend([
                "-" * 60,
                f"CONSULTA {numero} - {titulo}",
                "-" * 60
            ])

            try:
                resultado = grafo.query(consulta)
                filas = list(resultado)

                columnas = [
                    str(variable)
                    for variable in resultado.vars
                ]

                informe.append(
                    " | ".join(columnas)
                )

                for fila in filas:
                    informe.append(
                        " | ".join(
                            str(valor) if valor is not None
                            else "NULL"
                            for valor in fila
                        )
                    )

                informe.append(
                    f"Filas obtenidas: {len(filas)}"
                )

                if not filas:
                    informe.append("Sin resultados.")

                correctas += 1

            except Exception as error:
                informe.append(f"ERROR: {error}")
                errores += 1

            informe.append("")

        # 5. Resumen de ejecucion
        informe.extend([
            "=" * 60,
            "RESUMEN FINAL",
            f"Consultas ejecutadas correctamente: {correctas}",
            f"Consultas con errores: {errores}",
            "=" * 60
        ])

        texto = "\n".join(informe)

        print(texto)

        # 6. Guardar informe
        salida = BASE_DIR / args.salida
        salida.write_text(texto, encoding="utf-8")

        print(f"\nInforme guardado en: {salida}")

        return 0 if errores == 0 else 1

    except Exception as error:
        print(f"Error: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
