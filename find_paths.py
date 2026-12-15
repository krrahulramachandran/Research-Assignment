"""Chapter 4 (SQ3): attack and fault propagation pathways in the knowledge graph.

Steps (Section 4.1 to 4.3 of the report):
1. Connections between systems: for each medium, the system that outputs it is connected to the
   system that inputs it (Algorithm 1 of Kougiatsos et al., 2025)         -> Figure 4.1
2. Entry points: a SPARQL query finds every medium an attacker can spoof and the system that
   inputs it.
3. Pathways: NetworkX follows the connections from the entry system to the navigation systems,
   once per operational mode, using only the systems that are usedIn that mode.

Two worked examples (change them below if needed):
  attack: the medium ATTACK_MEDIUM is spoofed      -> chapter4_output/attack_<medium>.png
  fault : the system FAULT_SYSTEM fails            -> chapter4_output/fault_<system>.png

Run:  python find_paths.py figure11_ontology.owl
Needs: pip install owlready2 networkx matplotlib
"""
import os, sys
from owlready2 import get_ontology, default_world
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams["font.family"] = "DejaVu Sans"

ATTACK_MEDIUM = "d01"             # Example 1: the GNSS signal received by Vessel A is spoofed
FAULT_SYSTEM = "aisTransponderA"  # Example 2: the AIS transponder of Vessel A fails

path = sys.argv[1] if len(sys.argv) > 1 else "figure11_ontology.owl"
OUT = "chapter4_output"
os.makedirs(OUT, exist_ok=True)
onto = get_ontology(path).load()
label = lambda x: str(x.label.first()) if x.label else x.name
L = {i.name: label(i) for i in onto.individuals()}

# --- 1. Connections between systems (Algorithm 1 of Kougiatsos et al.) -----------------------
S = nx.MultiDiGraph()
systems = [s.name for s in onto.System.instances()]
S.add_nodes_from(systems)
mclass = {}
for m in onto.Medium.instances():
    mclass[m.name] = m.is_a[0].name
    for s in onto.System.instances():
        if m in s.hasOutput:
            for r in onto.System.instances():
                if m in r.hasInput:
                    S.add_edge(s.name, r.name, medium=m.name)
print(f"Connections between systems: {S.number_of_edges()}")
for u, v, d in sorted(S.edges(data=True), key=lambda e: e[2]["medium"]):
    print(f"  {d['medium']}: {L[u]} -> {L[v]} ({mclass[d['medium']]})")
targets = [n.name for n in onto.NavigationSystem.instances()]
plat = {s.name: s.locatedOn.name for s in onto.System.instances() if s.locatedOn}
modes = {}                                   # operational mode -> systems used in it
for s in onto.System.instances():
    for mo in s.usedIn:
        modes.setdefault(mo.name, set()).add(s.name)
mode_order = [m for m in ("transit", "berthing") if m in modes] + [m for m in modes if m not in ("transit", "berthing")]

def pathways(start, mode):
    """Every pathway from a system to the navigation systems in one mode, as lists of edges."""
    if start not in modes[mode]:
        return []
    H = S.subgraph(modes[mode])               # only the systems used in this mode
    found = []
    for t in targets:
        if t in H and t != start:
            found += [list(p) for p in nx.all_simple_edge_paths(H, start, t)]
    return found

def describe(edges):
    text = L[edges[0][0]]
    for u, v, k in edges:
        text += f" -[{S.edges[u, v, k]['medium']}]-> {L[v]}"
    return text

def report(paths, prefix=""):
    for i, p in enumerate(paths, 1):
        print(f"    pathway {i}: {prefix}{describe(p)}")
    for t in sorted({p[-1][1] for p in paths}):
        via = set.intersection(*[{u for u, v, k in p} for p in paths if p[-1][1] == t])
        n = sum(1 for p in paths if p[-1][1] == t)
        print(f"    to {L[t]}: {n} pathway(s), all through {', '.join(L[x] for x in systems if x in via)}")

# --- 2. Entry points of attacks (SPARQL) ------------------------------------------------------
query = f"""PREFIX : <{onto.base_iri}>
SELECT ?attacker ?medium ?system WHERE {{
  ?attacker :canSpoof ?medium .
  ?system   :hasInput ?medium .
}} ORDER BY ?medium"""
print("\nSPARQL query:\n" + query)
entries = [tuple(x.name for x in r) for r in default_world.sparql(query)]
print("\nEntry points (attacker, medium, system that inputs it) and pathways to navigation systems:")
print("  " + " " * 52 + "  ".join(f"{L[m]:>9s}" for m in mode_order))
for a, m, s in entries:
    counts = "  ".join(f"{len(pathways(s, mo)):9d}" for mo in mode_order)
    print(f"  {L[a]:13s} spoofs {m} -> {L[s]:24s}{counts}")

# --- 3. Example 1: attack ----------------------------------------------------------------------
att = [(a, m, s) for a, m, s in entries if m == ATTACK_MEDIUM]
if not att:
    sys.exit(f"No attacker can spoof {ATTACK_MEDIUM}")
attacker, _, entry = att[0]
A = {mo: pathways(entry, mo) for mo in mode_order}
print(f"\nExample 1: {L[attacker]} spoofs {ATTACK_MEDIUM}, which enters {L[entry]}")
for mo in mode_order:
    print(f"  {L[mo]}: {len(A[mo])} pathway(s)")
    report(A[mo], f"{L[attacker]} -[{ATTACK_MEDIUM}]-> ")

# --- 3. Example 2: fault ----------------------------------------------------------------------
F = {mo: pathways(FAULT_SYSTEM, mo) for mo in mode_order}
lost = sorted({S.edges[e]["medium"] for e in S.out_edges(FAULT_SYSTEM, keys=True)})
print(f"\nExample 2: {L[FAULT_SYSTEM]} fails; its outputs {', '.join(lost)} are lost")
for mo in mode_order:
    used = "used" if FAULT_SYSTEM in modes[mo] else "not used"
    print(f"  {L[mo]} ({L[FAULT_SYSTEM]} {used}): {len(F[mo])} pathway(s)")
    report(F[mo])

# --- Figures ---------------------------------------------------------------------------------
spos = {"gnssSatellites": (0, 4.9), "gnssReceiverA": (-5.0, 2.2), "aisTransponderA": (-1.9, 2.2),
        "navigationSystemA": (-5.0, 0.3), "aisTransponderB": (1.9, 2.2), "gnssReceiverB": (5.0, 2.2),
        "navigationSystemB": (3.45, 0.3), "vtsCentre": (0, -1.8)}
for i, n in enumerate(n for n in systems if n not in spos):
    spos[n] = (-5.0 + 3.0 * i, -3.2)

def frame(ax, grey=False):
    ax.axis("off"); ax.set_xlim(-6.6, 6.6); ax.set_ylim(-2.7, 5.85)
    groups = {}
    for n, pl in plat.items():
        groups.setdefault(pl, []).append(n)
    for pl, members in groups.items():
        xs = [spos[m][0] for m in members]; ys = [spos[m][1] for m in members]
        x0, x1, y0, y1 = min(xs) - 1.15, max(xs) + 1.15, min(ys) - 0.55, max(ys) + 0.8
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ls="--", lw=0.8,
                               ec="#bbbbbb" if grey else "#888888"))
        top = max(ys) >= 4
        ax.text(x0 + 0.08, y1 - 0.06 if top else y0 + 0.06, L[pl], fontsize=10, style="italic",
                color="#999999" if grey else "#555555", va="top" if top else "bottom")

def edge_label(ax, u, v, text, **kw):
    (x1, y1), (x2, y2) = spos[u], spos[v]
    mx, my = x1 + 0.55 * (x2 - x1), y1 + 0.55 * (y2 - y1)
    if y1 == y2:
        mx, my = (x1 + x2) / 2, y1 + 0.42
    ax.text(mx, my, text, ha="center", va="center", zorder=5, bbox=dict(fc="white", ec="none", pad=0.5), **kw)

# Figure 4.1: all connections between systems, with the media the attackers can spoof
apos = {"gnssSpoofer": (0, 3.75), "aisSpoofer": (0, 0.9)}
attackers = [a.name for a in onto.Attacker.instances()]
for i, a in enumerate(a for a in attackers if a not in apos):
    apos[a] = (3.0 + 2.0 * i, 4.9)
fig, ax = plt.subplots(figsize=(10, 7.0))
frame(ax)
box = {}
for n, (x, y) in spos.items():
    box[n] = ax.text(x, y, L[n], ha="center", va="center", fontsize=11, zorder=3,
                     bbox=dict(boxstyle="round,pad=0.45", fc="white", ec="black", lw=1))
for n, (x, y) in apos.items():
    box[n] = ax.text(x, y, L[n], ha="center", va="center", fontsize=11, zorder=3,
                     bbox=dict(boxstyle="round,pad=0.45", fc="#f6d5d5", ec="#b22222", lw=1))
fig.canvas.draw()
mid = {}
for u, v, d in S.edges(data=True):
    ax.annotate("", xy=spos[v], xytext=spos[u], zorder=4,
                arrowprops=dict(arrowstyle="-|>", lw=1.3, color="black", mutation_scale=15, shrinkA=0, shrinkB=0,
                                patchA=box[u].get_bbox_patch(), patchB=box[v].get_bbox_patch()))
    edge_label(ax, u, v, f"{d['medium']}\n{mclass[d['medium']]}", fontsize=8.5, linespacing=1.0)
    (x1, y1), (x2, y2) = spos[u], spos[v]
    f = 0.5 if y1 == y2 else 0.4                   # point on the connection that an attacker targets
    mid[d["medium"]] = (x1 + f * (x2 - x1), y1 + f * (y2 - y1))
for a in attackers:
    for m in getattr(onto, a).canSpoof:
        if m.name in mid:
            ax.annotate("", xy=mid[m.name], xytext=apos[a], zorder=2,
                        arrowprops=dict(arrowstyle="-|>", lw=2.0, ls=(0, (5, 3)), color="#b22222", mutation_scale=16,
                                        patchA=box[a].get_bbox_patch(), shrinkA=0, shrinkB=2))
plt.tight_layout()
plt.savefig(os.path.join(OUT, "kg_systems.png"), dpi=250, bbox_inches="tight"); plt.close()
print(f"\nSaved {os.path.join(OUT, 'kg_systems.png')}  (Figure 4.1)")

def draw(paths_by_mode, colour, fill, filename, failed=None, attack=None):
    """One panel per mode; the pathways are highlighted, systems not used in the mode are greyed."""
    fig, axes = plt.subplots(1, len(mode_order), figsize=(7.2 * len(mode_order), 6.4))
    for ax, mo in zip(axes, mode_order):
        paths, used = paths_by_mode[mo], modes[mo]
        frame(ax, grey=True)
        ax.set_title(f"{L[mo]}: {len(paths)} pathway{'s' if len(paths) != 1 else ''}", fontsize=13, weight="bold")
        on_path = {e for p in paths for e in p}
        reached = {u for p in paths for u, v, k in p} | {p[-1][1] for p in paths}
        bx = {}
        for n, (x, y) in spos.items():
            hit, active = n in reached, n in used
            fc = fill if hit else "white" if active else "#f4f4f4"
            if n == failed and active:
                fc = "#f5b041"
            bx[n] = ax.text(x, y, L[n], ha="center", va="center", fontsize=10.5, zorder=3,
                            color="black" if active else "#b0b0b0",
                            bbox=dict(boxstyle="round,pad=0.45", fc=fc,
                                      ec=colour if hit or (n == failed and active) else "#888888" if active else "#c8c8c8",
                                      lw=1.8 if hit else 0.9, ls="-" if active else "--"))
        if attack:
            bx["_a"] = ax.text(-2.6, 4.9, L[attack[0]], ha="center", va="center", fontsize=10.5, zorder=3,
                               bbox=dict(boxstyle="round,pad=0.45", fc="#f6d5d5", ec="#b22222", lw=1.2))
        fig.canvas.draw()
        for u, v, k, d in S.edges(keys=True, data=True):
            hit = (u, v, k) in on_path or (attack and d["medium"] == attack[1] and u in used and v in used)
            active = u in used and v in used
            ax.annotate("", xy=spos[v], xytext=spos[u], zorder=4 if hit else 2,
                        arrowprops=dict(arrowstyle="-|>", lw=2.4 if hit else 1.0,
                                        color=colour if hit else "#9a9a9a" if active else "#d6d6d6",
                                        ls="-" if active else "--", mutation_scale=16, shrinkA=0, shrinkB=0,
                                        patchA=bx[u].get_bbox_patch(), patchB=bx[v].get_bbox_patch()))
            edge_label(ax, u, v, d["medium"], fontsize=9.5, color="black" if hit else "#aaaaaa",
                       weight="bold" if hit else "normal")
        if attack:
            u0 = next(u for u, v, d in S.edges(data=True) if d["medium"] == attack[1])
            (x1, y1), (x2, y2) = spos[u0], spos[attack[2]]
            ax.annotate("", xy=(x1 + 0.4 * (x2 - x1), y1 + 0.4 * (y2 - y1)), xytext=(-2.6, 4.9), zorder=4,
                        arrowprops=dict(arrowstyle="-|>", lw=2.0, color="#b22222", ls="--", mutation_scale=16,
                                        patchA=bx["_a"].get_bbox_patch(), shrinkA=0, shrinkB=2))
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, filename), dpi=250, bbox_inches="tight"); plt.close()
    print(f"Saved {os.path.join(OUT, filename)}")

draw(A, "#c0392b", "#fde2e2", f"attack_{ATTACK_MEDIUM}.png", attack=(attacker, ATTACK_MEDIUM, entry))
draw(F, "#d35400", "#fdebd0", f"fault_{FAULT_SYSTEM}.png", failed=FAULT_SYSTEM)
