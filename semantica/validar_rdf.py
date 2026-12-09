
from pathlib import Path
from datetime import datetime
import argparse
import sys

from rdflib import Graph, Namespace, RDF
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parent
SCHEMA = Namespace("https://schema.org/")


def main():
    parser = argparse.ArgumentParser(
        description="Validacion RDF del proyecto APD"
    )

    parser.add_argument(
        "archivos",
        nargs="*",
        default=["prueba_rdf.ttl"],
        help="Archivos RDF que se quieren validar"
    )

    parser.add_argument(
        "--salida",
        default="resultados_validacion.txt",
        help="Archivo del informe"
    )

    args = parser.parse_args()

    try:
        # Cargar y combinar los archivos RDF
        grafo = Graph()

        for archivo in args.archivos:
            ruta = BASE_DIR / archivo
            grafo.parse(str(ruta))
            print(f"Archivo cargado: {ruta.name}")

        if len(grafo) == 0:
            raise ValueError("El grafo RDF esta vacio.")

        # Cargar restricciones SHACL
        shapes = Graph()
        shapes.parse(
            str(BASE_DIR / "shapes.ttl"),
            format="turtle"
        )

        # Calcular estadisticas
        estaciones = set(
            grafo.subjects(RDF.type, SCHEMA.CivicStructure)
        )

        municipios = set(
            grafo.subjects(RDF.type, SCHEMA.AdministrativeArea)
        )

        operadores = set(
            grafo.subjects(RDF.type, SCHEMA.Organization)
        )

        enlaces_wikidata = {
            (s, o)
            for s, o in grafo.subject_objects(SCHEMA.sameAs)
            if str(o).startswith((
                "http://www.wikidata.org/entity/",
                "https://www.wikidata.org/entity/"
            ))
        }

        # Ejecutar la validacion SHACL
        conforms, report_graph, report_text = validate(
            data_graph=grafo,
            shacl_graph=shapes,
            inference="none",
            abort_on_first=False
        )

        # Generar informe
        informe = "\n".join([
            "=" * 55,
            "PROYECTO APD - VALIDACION RDF",
            "=" * 55,
            f"Fecha: {datetime.now():%Y-%m-%d %H:%M:%S}",
            f"Archivos: {', '.join(args.archivos)}",
            "",
            "ESTADISTICAS DEL GRAFO",
            f"Tripletas totales: {len(grafo)}",
            f"Estaciones: {len(estaciones)}",
            f"Municipios: {len(municipios)}",
            f"Operadores: {len(operadores)}",
            f"Enlaces Wikidata: {len(enlaces_wikidata)}",
            "",
            "RESULTADO SHACL",
            str(report_text),
            "",
            "ESTADO FINAL: " + (
                "VALIDO" if conforms else "NO VALIDO"
            ),
            "=" * 55
        ])

        print()
        print(informe)

        # Guardar resultados
        salida = BASE_DIR / args.salida
        salida.write_text(informe, encoding="utf-8")

        print(f"\nInforme guardado en: {salida}")

        return 0 if conforms else 1

    except Exception as error:
        print(f"Error durante la validacion: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
