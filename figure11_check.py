"""Model checks for the Chapter 2 ontology (figure11_ontology.owl): coverage, consistency, traceability.

Coverage    : every system has a platform, an operator and at least one operational mode, and each of the
              nine arrows of Figure 1.1 is a medium with one system that outputs it and one that inputs it.
Consistency : HermiT finds no contradiction; a test copy in which d04 has a second sender must be inconsistent.
Traceability: a SPARQL query lists every class, property and individual without a source (rdfs:seeAlso),
              and the assumptions (rdfs:comment starting with "Assumption") are listed.
Run:  python figure11_check.py figure11_ontology.owl     Needs: pip install owlready2  (and Java)
"""
import os, sys
import owlready2
from owlready2 import (get_ontology, sync_reasoner_hermit, default_world, World,
                       OwlReadyInconsistentOntologyError)
owlready2.JAVA_EXE = r"D:\MULTI-MACHINE\RESEARCH ASSIGNMENT\Protege-5.6.9-win\Protege-5.6.9\jre\bin\java.exe"
if not os.path.exists(owlready2.JAVA_EXE):
    owlready2.JAVA_EXE = "java"   # Java on the PATH (Linux, macOS)

path = sys.argv[1] if len(sys.argv) > 1 else "figure11_ontology.owl"
onto = get_ontology(path).load()
name = lambda x: str(x.label.first()) if x.label else x.name
print("Classes:", len(list(onto.classes())), "| object properties:", len(list(onto.object_properties())),
      "| data properties:", len(list(onto.data_properties())), "| individuals:", len(list(onto.individuals())))

# --- Coverage -------------------------------------------------------------------------------
print("\n[Coverage]")
systems = list(onto.System.instances())
for s in systems:
    missing = [p for p in ("locatedOn", "operatedBy", "usedIn") if not getattr(s, p)]
    print(f"  {name(s):20s} on {name(s.locatedOn):12s} operated by {name(s.operatedBy[0]) if s.operatedBy else '-':28s}"
          + f"modes: {', '.join(name(m) for m in s.usedIn)}" + (f"  MISSING: {missing}" if missing else ""))
arrows = 0
for m in sorted(onto.Medium.instances(), key=lambda m: m.name):
    for s in [s for s in systems if m in s.hasOutput]:
        for r in [r for r in systems if m in r.hasInput]:
            arrows += 1
            print(f"  {m.name} ({m.is_a[0].name}): output of {name(s)}, input of {name(r)}")
print(f"  Media with one sender and one receiver: {arrows} (Figure 1.1 has 9 arrows)")
for mo in onto.OperationalMode.instances():
    print(f"  {name(mo)}: used by {len([s for s in systems if mo in s.usedIn])} systems")

# --- Consistency ----------------------------------------------------------------------------
print("\n[Consistency]")
with onto:
    sync_reasoner_hermit()          # raises an error if the ontology is inconsistent
print("  HermiT: consistent; unsatisfiable classes:", list(default_world.inconsistent_classes()))
test = World(); t = test.get_ontology(path).load()
with t:
    t.vtsCentre.hasOutput.append(t.d04)          # d04 given a second sender
try:
    with t:
        sync_reasoner_hermit(test)
    print("  Test (d04 with two senders): NOT detected")
except OwlReadyInconsistentOntologyError:
    print("  Test (d04 with two senders): inconsistent, as expected")

# --- Traceability ---------------------------------------------------------------------------
print("\n[Traceability]")
q = """
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?entity WHERE {
  { ?entity a owl:Class } UNION { ?entity a owl:ObjectProperty } UNION
  { ?entity a owl:DatatypeProperty } UNION { ?entity a owl:NamedIndividual }
  FILTER(isIRI(?entity))
  FILTER NOT EXISTS { ?entity rdfs:seeAlso ?source }
}"""
missing = list(default_world.sparql(q))
print("  Entities without a source (SPARQL):", [e[0].name for e in missing] or "none")
print("  Assumptions marked in the ontology:")
for e in list(onto.individuals()) + [onto.metadata]:
    for c in getattr(e, "comment", []):
        if str(c).startswith("Assumption"):
            print("   -", c)
for c in onto.metadata.comment:
    if "Assumption" in str(c):
        print("   -", str(c)[str(c).index("Assumption"):])
