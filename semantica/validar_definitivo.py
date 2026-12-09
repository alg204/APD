from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import argparse, re, sys
from rdflib import Graph, Namespace, RDF, URIRef, XSD
from rdflib.compare import isomorphic

BASE = Path(__file__).resolve().parent
S = Namespace('https://schema.org/')
NS = 'https://apd-recarga.es/recurso/'

def load(name):
    p = BASE / name
    if not p.is_file(): raise FileNotFoundError(p)
    return Graph().parse(p.as_posix(), format='json-ld' if p.suffix == '.jsonld' else 'turtle')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ttl', default='puntos_recarga.ttl')
    ap.add_argument('--jsonld', default='puntos_recarga.jsonld')
    ap.add_argument('--enlaces', nargs='*', default=[])
    ap.add_argument('--bd', action='store_true', help='Comparar hecho_id con PostgreSQL (variables PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASS)')
    ap.add_argument('--sin-shacl', action='store_true', help='Solo diagnostico parcial; no certifica SHACL')
    ap.add_argument('--salida', default='resultados_rdf_definitivo.txt')
    args = ap.parse_args()
    lines=[]; errors=[]; warnings=[]
    g=load(args.ttl); j=load(args.jsonld)
    eq=(set(g)==set(j)) if not any(t.__class__.__name__=="BNode" for graph in (g,j) for triple in graph for t in triple) else isomorphic(g,j)
    lines += [f'Turtle: {len(g)} tripletas', f'JSON-LD: {len(j)} tripletas', f'Grafos equivalentes: {eq}']
    if not eq: errors.append('Turtle y JSON-LD no equivalentes')
    original=set(g.subjects(RDF.type,S.Place))
    entities=set(g.subjects(RDF.type,S.AdministrativeArea)) | set(g.subjects(RDF.type,S.Organization)) | original
    for file in args.enlaces:
        extra=load(file)
        for subject,obj in extra.subject_objects(S.sameAs):
            if subject not in entities: errors.append(f'Enlace con sujeto ajeno al grafo base: {subject}')
        g += extra
    if not original: errors.append('No hay puntos en el grafo base')
    if not args.sin_shacl:
        from pyshacl import validate
        ok,_,report=validate(g, shacl_graph=load('shapes_definitivo.ttl'), inference='none')
        lines += [f'SHACL: {ok}', str(report)]
        if not ok: errors.append('SHACL no conforme')
    else: warnings.append('SHACL no ejecutado')
    sources=Counter(); missing=Counter(); types=Counter(); ids=set()
    required={'acceso_publico','corriente','fuente','id_origen','numero_tomas','operativo','potencia_kw','potencia_total_kw','recarga_rapida','tipo_acceso','tipo_conector'}
    for p in sorted(original):
        ident=g.value(p,S.identifier)
        if ident is not None:
            if str(p)!=NS+'punto/'+str(ident): errors.append(f'URI/ID incoherente: {p}')
            ids.add(str(ident))
        props=defaultdict(list)
        for v in g.objects(p,S.additionalProperty):
            props[str(g.value(v,S.name))].append(g.value(v,S.value))
        for key in required-props.keys(): missing[key]+=1
        for key,vals in props.items():
            if len(vals)!=1: errors.append(f'Propiedad repetida {p}: {key}')
        def val(key): return props[key][0] if props.get(key) else None
        sources[str(val('fuente'))]+=1
        for key in ('potencia_kw','potencia_total_kw'):
            if val(key) is not None: types[(key,str(val(key).datatype))]+=1
        try:
            power=Decimal(str(val('potencia_kw'))); total=Decimal(str(val('potencia_total_kw'))); n=Decimal(str(val('numero_tomas')))
            if not (power.is_finite() and total.is_finite() and n.is_finite() and 0<power<=400 and n>0 and n==int(n) and total==power*n): errors.append(f'Medidas incoherentes: {p}')
            if str(val('recarga_rapida')).lower()!=str(power>=50).lower(): errors.append(f'Indicador rapido incoherente: {p}')
        except (InvalidOperation, ValueError, TypeError): errors.append(f'Medidas ausentes o no numericas: {p}')
    if missing: warnings.append(f'Propiedades ausentes (revisar nulabilidad): {dict(missing)}')
    lines += [f'Fuentes: {dict(sources)}', f'Tipos de potencia: {dict(types)}']
    if sources.get('OSM',0)==0: warnings.append('No hay puntos OSM en el grafo base')
    if any(t=='None' for _,t in types): warnings.append('Potencias expresadas como texto, recomendable tipar como decimal')
    blocks=re.split(r'(?m)^# CONSULTA (\d+) - (.+)$',(BASE/'consultas_definitivas.sparql').read_text(encoding='utf-8-sig'))
    for i in range(1,len(blocks),3):
        num,title,q=blocks[i:i+3]; rows=list(g.query(q)); lines += [f'Consulta {num}: {title} ({len(rows)} filas)'] + [' | '.join(map(str,row)) for row in rows]
        if num in ('4','5','6') and rows: errors.append(f'Consulta {num}: {len(rows)} incidencias')
    for subject,obj in g.subject_objects(S.sameAs):
        if 'wikidata.org' in str(obj) and (not isinstance(obj,URIRef) or not re.fullmatch(r'https?://www\.wikidata\.org/entity/Q[1-9][0-9]*',str(obj))): errors.append(f'Enlace Wikidata mal formado: {subject} -> {obj}')
    if not args.enlaces: warnings.append('Enriquecimiento de Nico no incorporado como archivo adicional')
    if args.bd:
        import os, getpass, psycopg2
        with psycopg2.connect(host=os.getenv('PG_HOST','localhost'),port=os.getenv('PG_PORT','5432'),dbname=os.getenv('PG_DB','apd_recarga'),user=os.getenv('PG_USER') or input('Usuario PostgreSQL: '),password=os.getenv('PG_PASS') or getpass.getpass('Contrasena PostgreSQL: ')) as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT hecho_id FROM dw.fact_punto_recarga'); db={str(r[0]) for r in cur}
        lines += [f'Hechos BD: {len(db)}',f'IDs BD ausentes en RDF: {len(db-ids)}',f'IDs RDF ausentes en BD: {len(ids-db)}']
        if db!=ids: warnings.append('Cobertura no exacta bajo hipotesis identifier=hecho_id; confirmar con script de generacion')
    else: warnings.append('Cobertura PostgreSQL no comprobada')
    lines += ['ERRORES: '+str(len(errors))]+errors+['ADVERTENCIAS: '+str(len(warnings))]+warnings
    lines += ['ESTADO: '+('NO CONFORME' if errors else 'PARCIAL / CON ADVERTENCIAS' if warnings else 'CONTROLES SUPERADOS')]
    text='\n'.join(lines)+'\n'; (BASE/args.salida).write_text(text,encoding='utf-8'); print(text)
    return int(bool(errors))

if __name__=='__main__':
    sys.exit(main())
