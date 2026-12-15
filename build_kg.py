"""Chapter 3 (SQ2): from the Protege ontology to the knowledge graph and all figures of Chapter 3.

One run reads the ontology saved from Protege and writes everything to the folder chapter3_output:
  steps.png             Figure 3.1  the three steps, in general form
  triples_<medium>.png  Figure 3.4  the triples that describe that medium
  kg_full.png           Figure 3.5  the whole knowledge graph, with the two operational modes

Steps: (1) load the ontology with Owlready2 and check it with HermiT; (2) every object property
assertion (subject, property, object) is read as a triple; (3) every individual becomes a node and
every triple a labelled, directed edge of a NetworkX graph; the figures are drawn from that graph.
The connections between systems are derived in Chapter 4 (find_paths.py).

Run:  python build_kg.py figure11_ontology.owl 
Needs: pip install owlready2 networkx matplotlib, and Java (the one inside Protege is used
"""
import os, sys
from collections import Counter
import owlready2
from owlready2 import get_ontology, sync_reasoner_hermit
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "DejaVu Sans"    # ships with matplotlib: same look on every computer

# HermiT needs Java: use the one inside Protege if this folder sits next to it, otherwise Java on the PATH
owlready2.JAVA_EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Protege-5.6.9", "jre", "bin", "java.exe")
if not os.path.exists(owlready2.JAVA_EXE):
    owlready2.JAVA_EXE = "java"

path = sys.argv[1] if len(sys.argv) > 1 else "figure11_ontology.owl"
medium = sys.argv[2] if len(sys.argv) > 2 else "d04"
OUT = "chapter3_output"
os.makedirs(OUT, exist_ok=True)
out = lambda name: os.path.join(OUT, name)
import datetime
print(f"Reading {os.path.abspath(path)}")
print(f"  last saved {datetime.datetime.fromtimestamp(os.path.getmtime(path)):%Y-%m-%d %H:%M}")
onto = get_ontology(path).load()
with onto:
    sync_reasoner_hermit()                       # stops with an error if the ontology is inconsistent
label = lambda x: str(x.label.first()) if x.label else x.name

# --- 1-2. Knowledge graph: individuals as nodes, assertions as edges -------------------------
TOP = ["Attacker", "Actor", "Platform", "System", "Medium", "OperationalMode"]   # Attacker before Actor
def top_class(ind):                              # top-level class of Chapter 2, read from the ontology
    for t in TOP:
        c = getattr(onto, t, None)
        if c is not None and isinstance(ind, c):
            return t
    return "Other"
G = nx.MultiDiGraph()
for ind in onto.individuals():
    G.add_node(ind.name, label=label(ind), cls=ind.is_a[0].name, top=top_class(ind))
for prop in onto.object_properties():
    for s, o in prop.get_relations():
        G.add_edge(s.name, o.name, key=prop.name, property=prop.name)
print(f"Knowledge graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
for p, n in sorted(Counter(d["property"] for _, _, d in G.edges(data=True)).items()):
    print(f"  {p:11s} {n}")
nx.write_graphml(G, out("figure11_kg.graphml"))

# --- systems and media used in each operational mode, read from the assertions -------------
systems = [i.name for i in onto.System.instances()]
arrows = []                                       # (sender, receiver, medium, class of the medium)
for m in onto.Medium.instances():
    senders = [u for u, v, d in G.in_edges(m.name, data=True) if d["property"] == "hasOutput"]
    receivers = [u for u, v, d in G.in_edges(m.name, data=True) if d["property"] == "hasInput"]
    arrows += [(s_, r_, m.name, m.is_a[0].name) for s_ in senders for r_ in receivers]
modes = {}                                        # operational mode -> systems used in it
for u, v, d in G.edges(data=True):
    if d["property"] == "usedIn":
        modes.setdefault(v, set()).add(u)
for mo in sorted(modes):
    used = [a for a in arrows if a[0] in modes[mo] and a[1] in modes[mo]]
    print(f"{G.nodes[mo]['label']}: {len(modes[mo])} systems, {len(used)} media ({', '.join(sorted(a[2] for a in used))})")

print(f"Saved {out('figure11_kg.graphml')}")

# --- 4a. Figure 3.4: triples that describe one medium -----------------------------------------
# The triples about the medium itself (its sender, its receiver, any attacker, its class) and
# the platform of the systems that send and receive it, all read from the graph G.
if medium not in G:
    sys.exit(f"{medium} is not an individual of the ontology")
send = [u for u, v, d in G.in_edges(medium, data=True) if d["property"] == "hasOutput"]
recv = [u for u, v, d in G.in_edges(medium, data=True) if d["property"] == "hasInput"]
att = [u for u, v, d in G.in_edges(medium, data=True) if d["property"] == "canSpoof"]
triples = [(u, d["property"], medium) for u, v, d in G.in_edges(medium, data=True)]
for sysname in send + recv:
    triples += [(sysname, "locatedOn", v) for _, v, d in G.out_edges(sysname, data=True) if d["property"] == "locatedOn"]
cls = G.nodes[medium]["cls"]
triples.append((medium, "rdf:type", cls))
print(f"Triples that describe {medium}:")
for t in triples:
    print("  ({}, {}, {})".format(*t))

# Layout: sender left, receiver right, class below, platforms above, attackers further below
pos = {medium: (0, 0), cls: (0, -1.6)}
for i, n in enumerate(send): pos[n] = (-4.3, -1.0 * i)
for i, n in enumerate(recv): pos[n] = (4.3, -1.0 * i)
for i, n in enumerate(att):  pos[n] = (-4.3 + 8.6 * (i % 2), -2.6)
plats = [o for _, p, o in triples if p == "locatedOn"]
for p in dict.fromkeys(plats):
    xs = [pos[sn][0] for sn, pp, o in triples if pp == "locatedOn" and o == p]
    pos[p] = (sum(xs) / len(xs), 1.6)
fig, ax = plt.subplots(figsize=(10, 4.4))
ax.set_xlim(-6.0, 6.0); ax.set_ylim(-3.2 if att else -2.2, 2.2); ax.axis("off")
box = {}
for n, (x, y) in pos.items():
    text = G.nodes[n]["label"] if n in G else n
    style = "square,pad=0.6" if n == cls else "round,pad=0.6"
    box[n] = ax.text(x, y, text, ha="center", va="center", fontsize=14, zorder=3,
                     bbox=dict(boxstyle=style, fc="#eeeeee" if n == cls else "white", ec="black", lw=1))
fig.canvas.draw()
for sub, pred, obj in triples:
    col = "#b22222" if pred == "canSpoof" else "black"
    dashed = pred in ("rdf:type", "canSpoof")
    pA, pB = box[sub].get_bbox_patch(), box[obj].get_bbox_patch()
    # line (dashed for rdf:type and canSpoof), then a solid arrowhead on top of it
    ax.annotate("", xy=pos[obj], xytext=pos[sub], zorder=2,
                arrowprops=dict(arrowstyle="-", lw=1.2, color=col, ls="--" if dashed else "-",
                                patchA=pA, patchB=pB, shrinkA=0, shrinkB=0))
    ax.annotate("", xy=pos[obj], xytext=pos[sub], zorder=5,
                arrowprops=dict(arrowstyle="-|>,head_length=0.6,head_width=0.3", lw=0.01, color=col, patchA=pA, patchB=pB,
                                shrinkA=0, shrinkB=0, mutation_scale=16))
    (x1, y1), (x2, y2) = pos[sub], pos[obj]
    ax.text((x1 + x2) / 2 + (0.12 if x1 == x2 else 0), (y1 + y2) / 2 - (0.2 if y1 == y2 else 0), pred,
            ha="left" if x1 == x2 else "center", va="top" if y1 == y2 else "center", fontsize=13, color=col,
            bbox=dict(fc="white", ec="none", pad=1) if x1 != x2 and y1 != y2 else None, zorder=4)
plt.tight_layout()
plt.savefig(out(f"triples_{medium}.png"), dpi=250, bbox_inches="tight"); plt.close()
print(f"Saved {out(f'triples_{medium}.png')}  (Figure 3.4)")

# --- 4c. Figure 3.1: the three steps in general form ---------------------------------------
# One block per step, read from top to bottom: the title above, the example in a panel below.
# System 1 outputs medium m and System 2 inputs it; the rule holds for every medium of the model.
from matplotlib.patches import FancyBboxPatch, Circle
plt.rcParams["mathtext.fontset"] = "dejavusans"
S1, S2, M = "System 1", "System 2", "medium m"
fig, ax = plt.subplots(figsize=(6.2, 5.6))
XL, XR = 0.0, 12.0                                       # left and right edge of the panels
PH, TH, GAP = 2.2, 0.85, 0.75                            # panel height, title height, gap between blocks
tops = [16.0 - i * (PH + TH + GAP) for i in range(3)]    # top of each block
ax.set_xlim(-0.1, 12.1); ax.set_ylim(tops[2] - TH - PH - 0.1, tops[0] + 0.1); ax.axis("off")
titles = ["Specify the object property connections", "Read each assertion as a triple", "Build the graph"]
centre = {}
for i, top in enumerate(tops):
    ax.add_patch(Circle((XL + 0.35, top - TH / 2), 0.32, fc="black", ec="none"))
    ax.text(XL + 0.35, top - TH / 2, str(i + 1), color="white", ha="center", va="center", fontsize=11, weight="bold")
    ax.text(XL + 0.9, top - TH / 2, titles[i], fontsize=11.5, weight="bold", va="center")
    y0 = top - TH - PH
    ax.add_patch(FancyBboxPatch((XL, y0), XR - XL, PH, boxstyle="round,pad=0,rounding_size=0.2",
                                fc="#f6f6f6", ec="#b5b5b5", lw=1))
    centre[i + 1] = ((XL + XR) / 2, y0 + PH / 2)
    if i < 2:                                            # arrow down to the next block
        ax.annotate("", xy=((XL + XR) / 2, y0 - GAP + 0.05), xytext=((XL + XR) / 2, y0 - 0.05),
                    arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#555555", mutation_scale=16))
def box(x, y, text, fc="white"):
    t = ax.text(x, y, text, ha="center", va="center", fontsize=10, zorder=3,
                bbox=dict(boxstyle="round,pad=0.35", fc=fc, ec="black", lw=0.9))
    t.xy = (x, y)
    return t
def link(a, b, label):
    ax.annotate("", xy=b.xy, xytext=a.xy, zorder=4,
                arrowprops=dict(arrowstyle="-|>", lw=1.3, color="black", mutation_scale=15,
                                patchA=a.get_bbox_patch(), patchB=b.get_bbox_patch(), shrinkA=0, shrinkB=0))
    ax.text((a.xy[0] + b.xy[0]) / 2, a.xy[1] + 0.3, label, ha="center", va="bottom", fontsize=9.5)
def width(text):                                         # width of a box, in data units
    t = ax.text(0, 0, text, fontsize=10, bbox=dict(boxstyle="round,pad=0.3"))
    fig.canvas.draw()
    bb = t.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transData.inverted())
    t.remove()
    return bb.x1 - bb.x0
# 1: two connections, as entered in Protege
cx, cy = centre[1]
ax.text(cx, cy + 0.4, f"{S1}  $\\mathbf{{hasOutput}}$  {M}", ha="center", va="center", fontsize=10.5)
ax.text(cx, cy - 0.4, f"{S2}  $\\mathbf{{hasInput}}$  {M}", ha="center", va="center", fontsize=10.5)
# 2: the same connections as subject, property and object, in aligned columns
cx, cy = centre[2]
trip = [(S1, "hasOutput", M), (S2, "hasInput", M)]
cols = [max(width(r[k]) for r in trip) for k in range(3)]
gap = 0.35
x0 = cx - (sum(cols) + 2 * gap) / 2
xs = [x0, x0 + cols[0] + gap, x0 + cols[0] + cols[1] + 2 * gap]
for k, lab in enumerate(["subject", "property", "object"]):
    ax.text(xs[k] + cols[k] / 2, cy + 0.72, lab, ha="center", va="center", fontsize=9, color="#777777")
for r, y in zip(trip, [cy + 0.15, cy - 0.55]):
    for k, fc in enumerate(["white", "#dfe3f7", "#d9f2da"]):
        ax.text(xs[k] + cols[k] / 2, y, r[k], ha="center", va="center", fontsize=10, zorder=3,
                bbox=dict(boxstyle="round,pad=0.3", fc=fc, ec="black", lw=0.9))
# 3: the graph that the two triples form: System 1 -> medium m <- System 2
cx, cy = centre[3]
a = box(cx - 4.0, cy - 0.2, S1); m = box(cx, cy - 0.2, M, fc="#d9f2da"); b = box(cx + 4.0, cy - 0.2, S2)
fig.canvas.draw()
link(a, m, "hasOutput"); link(b, m, "hasInput")
plt.savefig(out("steps.png"), dpi=250, bbox_inches="tight"); plt.close()
print(f"Saved {out('steps.png')}  (Figure 3.1)")

# Figure 3.5:knowledge graph
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.lines import Line2D
colour = {"OperationalMode": "#f6e3a8", "Actor": "#cfe0f3", "Attacker": "#f4b6b6", "System": "#ffffff",
          "Medium": "#bfe3c0", "Platform": "#c7c7c7", "Other": "#e0e0e0"}
mode_colour = {"transit": "#1f5fa8", "berthing": "#e08a00"}        # usedIn edges, one colour per mode
top = lambda n: G.nodes[n]["top"]
# middle column as in Figure 1.1: satellites, the systems of Vessel A, the VTS centre, those of Vessel B
sys_order = ["gnssSatellites", "gnssReceiverA", "navigationSystemA", "aisTransponderA", "vtsCentre",
             "aisTransponderB", "navigationSystemB", "gnssReceiverB"]
# left column: each platform next to the actor that runs its systems
left_order = ["space", "gnssOperator", "crewA", "vesselA", "shore", "portAuthority", "vesselB", "crewB"]
col_sys = [n for n in sys_order if n in G and top(n) in ("System", "Other")] + \
          [n for n in G if top(n) in ("System", "Other") and n not in sys_order]
rank = {n: i for i, n in enumerate(col_sys)}
def neighbours(n):
    return [u for u, _ in G.in_edges(n)] + [v for _, v in G.out_edges(n)]
def sort_by_mean(nodes, ref):                    # by the mean position of the neighbours, to limit crossings
    def key(n):
        r = [ref[m] for m in neighbours(n) if m in ref]
        return (sum(r) / len(r) if r else 1e9, top(n) != "Platform", n)
    return sorted(nodes, key=key)
left = [n for n in G if top(n) in ("Platform", "Actor")]          # an individual added later is sorted in
cols = {"left": [n for n in left_order if n in left] + sort_by_mean([n for n in left if n not in left_order], rank),
        "sys": col_sys,
        "med": sort_by_mean([n for n in G if top(n) == "Medium"], rank)}
rank_med = {n: i * (len(col_sys) - 1) / max(1, len(cols["med"]) - 1) for i, n in enumerate(cols["med"])}
cols["att"] = sort_by_mean([n for n in G if top(n) == "Attacker"], rank_med)
col_mode = [m for m in ("transit", "berthing") if m in G] + \
           [n for n in G if top(n) == "OperationalMode" and n not in ("transit", "berthing")]

fig, ax = plt.subplots(figsize=(13, 7.8), dpi=250)
H = 4.6                                           # columns span y = -H .. +H
FS, BH = 9, 0.46                                  # font size and box height (data units)
def text_width(t, fs=FS):
    tt = ax.text(0, 0, t, fontsize=fs); fig.canvas.draw()
    bb = tt.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transData.inverted()); tt.remove()
    return bb.x1 - bb.x0
ax.set_xlim(-1.6, 17.4); ax.set_ylim(-H - 1.5, H + 1.5)
width = {k: max(text_width(G.nodes[n]["label"]) for n in v) + 0.35 for k, v in cols.items() if v}
GAP = {"left": 3.3, "sys": 3.0, "med": 1.4}       # gap to the next column on the right
X, x = {}, 0.0
for k in ("left", "sys", "med", "att"):
    if k in width:
        X[k] = x + width[k] / 2
        x += width[k] + GAP.get(k, 0)
fpos = {}
for k, nodes in cols.items():
    h = {"left": H - 0.5, "att": 1.8}.get(k, H)
    for i, n in enumerate(nodes):
        fpos[n] = (X[k], h - 2 * h * i / (len(nodes) - 1) if len(nodes) > 1 else 0.0)
gap_l = X["left"] + width["left"] / 2; gap_r = X["sys"] - width["sys"] / 2
for i, m in enumerate(col_mode):                  # modes above and below the gap left of the systems
    fpos[m] = ((gap_l + gap_r) / 2, (H + 0.95) * (1 if i % 2 == 0 else -1))
colw = {n: width[k] for k, v in cols.items() for n in v}
colw.update({m: min(2.6, 0.85 * (gap_r - gap_l)) for m in col_mode})
rect = {}
for n, d in G.nodes(data=True):
    cx, cy = fpos[n]; w = colw[n]; is_mode = d["top"] == "OperationalMode"
    rect[n] = (cx - w / 2, cy - BH / 2, cx + w / 2, cy + BH / 2)
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - BH / 2), w, BH, boxstyle="round,pad=0,rounding_size=0.07",
                                fc=colour[d["top"]], ec="black", lw=0.8, zorder=3))
    ax.text(cx, cy, d["label"], ha="center", va="center", fontsize=FS + 1 if is_mode else FS,
            weight="bold" if is_mode else "normal", zorder=4)
ax.set_xlim(-0.3, x + 0.3); ax.axis("off")

# side of a box that an edge uses, and the points along that side
def side(n, other):
    if top(n) == "OperationalMode":
        return "bottom" if fpos[n][1] > 0 else "top"
    if top(other) == "OperationalMode":
        return "left"
    return "right" if fpos[other][0] > fpos[n][0] else "left"
attach = {}                                       # (node, side) -> list of (other end, edge key)
edges = [(u, v, d["property"]) for u, v, d in G.edges(data=True)]
for u, v, p in edges:
    attach.setdefault((u, side(u, v)), []).append((v, (u, v, p)))
    attach.setdefault((v, side(v, u)), []).append((u, (u, v, p)))
point = {}
for (n, sd), lst in attach.items():
    x0, y0, x1, y1 = rect[n]
    if sd in ("left", "right"):                   # top to bottom, by the height of the other end
        lst.sort(key=lambda t: -fpos[t[0]][1])
        xx = x0 - 0.02 if sd == "left" else x1 + 0.02
        for k, (o, e) in enumerate(lst):
            point[(n, e)] = (xx, y1 - (y1 - y0) * (0.15 + 0.7 * (k + 0.5) / len(lst)))
    else:                                          # mode box: the nearest system gets the right-most point
        lst.sort(key=lambda t: abs(fpos[t[0]][1] - fpos[n][1]))
        yy = y0 - 0.02 if sd == "bottom" else y1 + 0.02
        for k, (o, e) in enumerate(lst):
            point[(n, e)] = (x1 - (x1 - x0) * (0.06 + 0.88 * (k + 0.5) / len(lst)), yy)

def arrow(a, b, col, lw, dashed=False, z=2):
    head = "-|>,head_length=0.45,head_width=0.2"
    if dashed:                                    # dashed line with a solid head
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-", lw=lw, color=col, ls=(0, (5, 3)),
                                     shrinkA=0, shrinkB=0, zorder=z))
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle=head, lw=0.01, color=col, shrinkA=0, shrinkB=0,
                                     mutation_scale=16, zorder=z + 0.1))
    else:
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle=head, lw=lw, color=col, shrinkA=0, shrinkB=0,
                                     mutation_scale=12, zorder=z))
drawn = []
for u, v, p in edges:
    e = (u, v, p); a, b = point[(u, e)], point[(v, e)]
    if p == "usedIn":
        arrow(a, b, mode_colour.get(v, "#555555"), 1.0, z=2.2)
    elif p == "canSpoof":
        arrow(a, b, "#b22222", 2.0, dashed=True, z=2.5)
    else:
        arrow(a, b, "#4d4d4d", 0.8)
    drawn.append((u, v, a, b))

# check: no edge may pass through a box other than its own two ends
def crosses(a, b, r):
    x0, y0, x1, y1 = r
    return any(x0 < a[0] + t * (b[0] - a[0]) < x1 and y0 < a[1] + t * (b[1] - a[1]) < y1
               for t in [i / 400 for i in range(1, 400)])
hits = {(u, v, n) for u, v, a, b in drawn for n, r in rect.items() if n not in (u, v) and crosses(a, b, r)}
print(f"Edges passing through a box: {len(hits)}")
for u, v, n in sorted(hits):
    print(f"  {G.nodes[u]['label']} -> {G.nodes[v]['label']} passes through {G.nodes[n]['label']}")

used = {d["top"] for _, d in G.nodes(data=True)}
handles = [Line2D([], [], marker="s", ls="", ms=10, mfc=c, mec="black", label=n)
           for n, c in colour.items() if n in used]
handles += [Line2D([], [], color=mode_colour[m], lw=1.6, label=f"usedIn {G.nodes[m]['label'].lower()}")
            for m in mode_colour if m in G]
handles += [Line2D([], [], color="#b22222", lw=2.0, ls=(0, (5, 3)), label="canSpoof")]
ax.legend(handles=handles, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.0), fontsize=10)
plt.savefig(out("kg_full.png"), dpi=250, bbox_inches="tight"); plt.close()
print(f"Saved {out('kg_full.png')}  (Figure 3.5)")
print(f"Done. Upload steps.png, triples_d04.png and kg_full.png from {OUT} to Overleaf.")