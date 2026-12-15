"""Independent check of build_kg.py: count the connections in the Protege file with a second
library (rdflib, not Owlready2) and compare them with the knowledge graph that build_kg.py saved.

Run:  python verify_kg.py figure11_ontology.owl chapter3_output/figure11_kg.graphml
Needs: pip install rdflib networkx
"""
import sys
from collections import Counter
import rdflib
import networkx as nx
from rdflib.namespace import OWL, RDF

owl_file = sys.argv[1] if len(sys.argv) > 1 else "figure11_ontology.owl"
kg_file = sys.argv[2] if len(sys.argv) > 2 else "chapter3_output/figure11_kg.graphml"

# 1. Read the Protege file directly: every triple whose predicate is an object property
g = rdflib.Graph().parse(owl_file)
props = set(g.subjects(RDF.type, OWL.ObjectProperty))
name = lambda x: str(x).split("#")[-1]
in_file = Counter()
file_triples = set()
for s, p, o in g:
    if p in props and isinstance(o, rdflib.URIRef):
        in_file[name(p)] += 1
        file_triples.add((name(s), name(p), name(o)))
individuals = {name(x) for x in g.subjects(RDF.type, OWL.NamedIndividual)}

# 2. Read the knowledge graph saved by build_kg.py
kg = nx.read_graphml(kg_file, force_multigraph=True)
kg_triples = {(u, d["property"], v) for u, v, d in kg.edges(data=True)}
in_kg = Counter(p for _, p, _ in kg_triples)

# 3. Compare
print(f"{'property':12s}{'Protege file':>14s}{'graph':>8s}")
for p in sorted(set(in_file) | set(in_kg)):
    print(f"{p:12s}{in_file[p]:>14d}{in_kg[p]:>8d}{'' if in_file[p] == in_kg[p] else '   <-- differs'}")
print(f"{'total':12s}{sum(in_file.values()):>14d}{sum(in_kg.values()):>8d}")
print(f"individuals: {len(individuals)} in the file, {kg.number_of_nodes()} nodes in the graph")
missing, extra = file_triples - kg_triples, kg_triples - file_triples
print("Every connection in the Protege file is in the graph, and nothing else:",
      "YES" if not missing and not extra and individuals == set(kg.nodes) else "NO")
for t in sorted(missing): print("  in the file but not in the graph:", t)
for t in sorted(extra):   print("  in the graph but not in the file:", t)
