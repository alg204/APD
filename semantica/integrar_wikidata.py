from pathlib import Path
from collections import Counter
import re
from rdflib import Graph, Namespace, RDF, URIRef

BASE = Path(__file__).resolve().parent
S = Namespace('https://schema.org/')
OLD = 'http://apd.ua.es/recarga/'
NEW = 'https://apd-recarga.es/recurso/'
OUT = BASE / 'wikidata' / 'resultados'
base = Graph().parse(BASE / 'puntos_recarga.ttl', format='turtle')
extra = Graph().parse(OUT / 'enlaces_sameas.ttl', format='turtle')
links, complement = Graph(), Graph()
links.bind('schema', S)
complement.bind('schema', S)
counts = Counter()
for subject, target in sorted(extra.subject_objects(S.sameAs)):
    match = re.fullmatch(re.escape(OLD) + r'(municipio|operador)/([0-9]+)', str(subject))
    if not match or not re.fullmatch(r'https?://www\.wikidata\.org/entity/Q[1-9][0-9]*', str(target)):
        raise ValueError(f'Enlace inesperado: {subject} -> {target}')
    kind, ident = match.groups()
    canonical = URIRef(NEW + kind + '/' + ident)
    expected = S.AdministrativeArea if kind == 'municipio' else S.Organization
    if (canonical, RDF.type, expected) in base:
        links.add((canonical, S.sameAs, target))
        counts[kind, 'integrados'] += 1
    else:
        for p, o in extra.predicate_objects(subject):
            complement.add((subject, p, o))
        counts[kind, 'complementarios'] += 1
assert len(links) + len(list(complement.triples((None, S.sameAs, None)))) == len(list(extra.triples((None, S.sameAs, None))))
merged = base + links
links.serialize(OUT / 'enlaces_integrados.ttl', format='turtle')
complement.serialize(OUT / 'enlaces_complementarios.ttl', format='turtle')
merged.serialize(BASE / 'puntos_recarga_enriquecido.ttl', format='turtle')
merged.serialize(BASE / 'puntos_recarga_enriquecido.jsonld', format='json-ld', indent=2)
assert set(Graph().parse(BASE / 'puntos_recarga_enriquecido.ttl', format='turtle')) == set(merged)
assert set(Graph().parse(BASE / 'puntos_recarga_enriquecido.jsonld', format='json-ld')) == set(merged)
report = '\n'.join([f'{k}: {v}' for k,v in sorted(counts.items())] + [f'Tripletas base: {len(base)}', f'Enlaces integrados: {len(links)}', f'Tripletas complementarias: {len(complement)}', f'Tripletas grafo enriquecido: {len(merged)}', 'Turtle y JSON-LD enriquecidos equivalentes: True'])
(OUT / 'integracion_wikidata.txt').write_text(report+'\n', encoding='utf-8')
print(report)
