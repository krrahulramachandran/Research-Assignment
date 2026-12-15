# Semantic Modelling of Waterborne Digital Systems in Short Sea Environments

Ontology and Python scripts for the TU Delft research assignment (ME54015, report 2026.MME.9228)
by Rahul Kaliyamoorthy Ramachandran, supervised by Dr. V. Reppa and Dr. N. Kougiatsos.

The ontology describes a port approach with two vessels, a vessel traffic service (VTS) centre and
the Global Navigation Satellite System (GNSS). The scripts turn it into a knowledge graph and trace
how a cyberattack or a fault propagates through the connected systems to the navigation of the vessels.

## Files

| File | What it does | In the report |
|---|---|---|
| `figure11_ontology.owl` | The OWL ontology, built in Protégé 5.6 (RDF/XML). Every script reads it. | Chapter 2 |
| `knowledge_graph.py` | Builds the knowledge graph (29 nodes, 55 edges) and saves `knowledge_graph.png` | Figure 3.5 |
| `build_kg.py` | Builds the knowledge graph and all Chapter 3 figures, in `chapter3_output/` | Figures 3.1, 3.4, 3.5; Table 3.5 |
| `figure11_check.py` | Model checks: coverage, consistency (HermiT) and traceability (SPARQL) | Table 3.4 |
| `draw_modes_scene.py` | Draws the two operational modes, transit and berthing, as a port scene | Figure 3.2 |
| `find_paths.py` | Derives the connections between systems, runs the attack and fault SPARQL queries and traces the pathways in each operational mode, in `chapter4_output/` | Figures 4.1–4.3; Tables 4.1–4.3 |
| `verify_kg.py` | Independent check: recounts the connections with rdflib and compares them with the graph saved by `build_kg.py` | Not in the report |

Each script reads the ontology on its own, so they can be run in any order
(`verify_kg.py` needs the output of `build_kg.py`).

## Installation

```
pip install -r requirements.txt
```

`knowledge_graph.py`, `build_kg.py` and `figure11_check.py` also run the HermiT reasoner, which needs
Java. If this folder is placed next to the Protégé installation (`Protege-5.6.9`), the Java inside
Protégé is used; otherwise Java must be on the PATH.

## Running

```
python knowledge_graph.py figure11_ontology.owl
python build_kg.py figure11_ontology.owl d04
python figure11_check.py figure11_ontology.owl
python draw_modes_scene.py figure11_ontology.owl
python find_paths.py figure11_ontology.owl
python verify_kg.py figure11_ontology.owl chapter3_output/figure11_kg.graphml
```

In `build_kg.py`, the second argument is the medium whose triples are drawn (Figure 3.4).
In `find_paths.py`, the two examples are set at the top of the script:
`ATTACK_MEDIUM = "d01"` (GNSS spoofing) and `FAULT_SYSTEM = "aisTransponderA"` (AIS transponder failure).
Change them to trace another attack or failure.
