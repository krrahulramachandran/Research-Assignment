"""Illustration of the two operational modes.

Run:  python draw_modes_scene.py
Needs: pip install rdflib matplotlib
"""
import sys
import rdflib
from rdflib import URIRef
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch, Circle
plt.rcParams["font.family"] = "DejaVu Sans"

F = "http://example.org/figure11#"
u = lambda n: URIRef(F + n)
g = rdflib.Graph(); g.parse(sys.argv[1] if len(sys.argv) > 1 else "figure11_ontology.owl")
name = lambda x: str(x).split("#")[1]
used = {}                                                      # mode -> systems used in it
for s, m in g.subject_objects(u("usedIn")):
    used.setdefault(name(m), set()).add(name(s))
sender = {name(m): name(s) for s, m in g.subject_objects(u("hasOutput"))}
receiver = {name(m): name(s) for s, m in g.subject_objects(u("hasInput"))}
label = {name(s): str(o) for s, o in g.subject_objects(rdflib.RDFS.label)}

WATER, LAND, QUAY = "#dcefff", "#efe6d2", "#cfc4ad"
ACTIVE, OFF = "#1f3b5a", "#c4c4c4"
COL = {"d01": "#2e7d32", "d02": "#2e7d32", "d05": "#1f5fa8", "d06": "#1f5fa8", "d09": "#b8860b"}

def ship(ax, x, y, heading, colour="#3d5a80"):
    """Simple ship seen from above: hull with a pointed bow and a white bridge at the stern."""
    L, B = 2.6, 0.75
    hull = [(-L / 2, -B / 2), (L / 2 - 0.55, -B / 2), (L / 2, 0), (L / 2 - 0.55, B / 2), (-L / 2, B / 2)]
    bridge = [(-L / 2 + 0.2, -B / 2 + 0.12), (-L / 2 + 0.75, -B / 2 + 0.12), (-L / 2 + 0.75, B / 2 - 0.12), (-L / 2 + 0.2, B / 2 - 0.12)]
    sgn = 1 if heading == "right" else -1
    tr = lambda p: (x + sgn * p[0], y + p[1])
    ax.add_patch(Polygon([tr(p) for p in hull], closed=True, fc=colour, ec="#1b2a3a", lw=1.2, zorder=4))
    ax.add_patch(Polygon([tr(p) for p in bridge], closed=True, fc="white", ec="#1b2a3a", lw=0.8, zorder=5))

def satellite(ax, x, y):
    ax.add_patch(Rectangle((x - 0.18, y - 0.18), 0.36, 0.36, fc="#555555", ec="black", zorder=4))
    for dx in (-0.75, 0.39):
        ax.add_patch(Rectangle((x + dx, y - 0.12), 0.36, 0.24, fc="#7fa7d9", ec="black", lw=0.8, zorder=4))
    ax.plot([x - 0.39, x - 0.18], [y, y], color="black", lw=1, zorder=3)
    ax.plot([x + 0.18, x + 0.39], [y, y], color="black", lw=1, zorder=3)

def tower(ax, x, y, on):
    c, e = ("#e8eef5", ACTIVE) if on else ("#f2f2f2", OFF)
    ax.add_patch(Rectangle((x - 0.22, y), 0.44, 1.1, fc=c, ec=e, lw=1.2, zorder=4))
    ax.add_patch(Polygon([(x - 0.45, y + 1.1), (x + 0.45, y + 1.1), (x + 0.32, y + 1.55), (x - 0.32, y + 1.55)],
                         fc=c, ec=e, lw=1.2, zorder=4))
    ax.plot([x, x], [y + 1.55, y + 1.95], color=e, lw=1.2, zorder=4)
    ax.text(x - 0.6, y + 0.55, "VTS centre" + ("" if on else "\n(not used)"), ha="right", va="center", fontsize=10.5,
            weight="bold", color=ACTIVE if on else "#a8a8a8", zorder=6)

def link(ax, p, q, medium, on, rad=0.0, lab_at=0.5, lab_off=(0, 0)):
    col = COL.get(medium, ACTIVE) if on else OFF
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=16, lw=2.0 if on else 1.2,
                                 ls="-" if on else (0, (4, 3)), color=col, connectionstyle=f"arc3,rad={rad}", zorder=3))
    mx, my = p[0] + lab_at * (q[0] - p[0]) + lab_off[0], p[1] + lab_at * (q[1] - p[1]) + lab_off[1]
    cls = {"d01": "GNSS signal", "d02": "GNSS signal", "d05": "AIS report", "d06": "AIS report", "d09": "traffic info"}[medium]
    ax.text(mx, my, f"{medium}\n{cls}", ha="center", va="center", fontsize=8.8, linespacing=1.0,
            color="black" if on else "#b0b0b0", zorder=6, bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))

def active(medium, mode):
    return sender[medium] in used[mode] and receiver[medium] in used[mode]

fig, axes = plt.subplots(1, 2, figsize=(15, 7.6))
SHORE = 2.3                                                    # top of the land strip
for ax, mode in zip(axes, ["transit", "berthing"]):
    ax.set_xlim(0, 12); ax.set_ylim(0, 9.6); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((0, SHORE), 12, 7.6 - SHORE, fc=WATER, ec="none", zorder=0))
    ax.add_patch(Rectangle((0, 0), 12, SHORE, fc=LAND, ec="none", zorder=1))
    ax.text(0.15, 0.12, "Shore (port)", ha="left", va="bottom", fontsize=9.5, style="italic", color="#7a6a4f", zorder=2)
    ax.text(0.15, 7.45, "Port area", ha="left", va="top", fontsize=9.5, style="italic", color="#5b7a99", zorder=2)
    ax.text(0.15, 9.5, "Space", ha="left", va="top", fontsize=9.5, style="italic", color="#777777")
    satellite(ax, 6.0, 8.7)
    ax.text(6.95, 8.7, "GNSS satellites", ha="left", va="center", fontsize=10.5, weight="bold", color=ACTIVE, zorder=6)
    V = (10.4, 0.35)
    tower(ax, *V, "vtsCentre" in used[mode])
    n_sys = len(used[mode]); n_med = sum(active(m, mode) for m in sender)
    if mode == "transit":
        ax.set_title(f"Transit: vessels move within the port area\nall {n_sys} systems used",
                     fontsize=12.5, weight="bold")
        ax.plot([0.3, 11.7], [4.9, 4.9], color="#9cc3e6", lw=1, ls=(0, (6, 4)), zorder=1)
        ax.text(11.65, 5.0, "fairway", ha="right", fontsize=8.5, style="italic", color="#5b7a99", zorder=2)
        A, B = (2.8, 5.9), (7.2, 3.9)
        ship(ax, *A, "right"); ship(ax, *B, "left")
        ax.annotate("", xy=(A[0] + 2.15, A[1]), xytext=(A[0] + 1.5, A[1]), arrowprops=dict(arrowstyle="-|>", color="#1b2a3a", lw=1.2))
        ax.annotate("", xy=(B[0] - 2.15, B[1]), xytext=(B[0] - 1.5, B[1]), arrowprops=dict(arrowstyle="-|>", color="#1b2a3a", lw=1.2))
        ax.text(A[0] - 0.6, A[1] + 0.5, "Vessel A", ha="center", va="bottom", fontsize=10.5, weight="bold", color="#1b2a3a", zorder=6)
        ax.text(B[0], B[1] - 0.5, "Vessel B", ha="center", va="top", fontsize=10.5, weight="bold", color="#1b2a3a", zorder=6)
        link(ax, (5.8, 8.45), (A[0] + 0.8, A[1] + 0.42), "d01", active("d01", mode), lab_at=0.5, lab_off=(-0.4, 0.1))
        link(ax, (6.2, 8.45), (B[0] + 0.3, B[1] + 0.45), "d02", active("d02", mode), lab_at=0.42, lab_off=(0.45, 0))
        link(ax, (A[0] + 1.0, A[1] - 0.4), (B[0] - 0.6, B[1] + 0.45), "d05", active("d05", mode), lab_at=0.5, lab_off=(0.55, 0.15))
        link(ax, (A[0] - 0.6, A[1] - 0.45), (V[0] - 0.5, V[1] + 1.3), "d06", active("d06", mode), rad=0.25, lab_at=0.42, lab_off=(-1.0, -0.8))
        link(ax, (V[0] - 0.1, V[1] + 2.0), (B[0] + 1.0, B[1] - 0.4), "d09", active("d09", mode), rad=0.2, lab_at=0.5, lab_off=(0.5, 0.15))
    else:
        ax.set_title(f"Berthing: vessels are brought alongside and moored\n{n_sys} of 8 systems used: the VTS centre is not",
                     fontsize=12.5, weight="bold")
        ax.add_patch(Rectangle((0.4, SHORE - 0.45), 8.9, 0.45, fc=QUAY, ec="#8a7c60", lw=1, zorder=2))
        ax.text(0.5, SHORE - 0.22, "quay", fontsize=8.5, style="italic", color="#5e523c", va="center", zorder=3)
        A, B = (2.9, SHORE + 0.5), (7.2, SHORE + 0.5)
        for bx in (A[0], B[0]):
            ax.text(bx, SHORE - 0.22, "berth", fontsize=8.5, style="italic", color="#5e523c", ha="center", va="center", zorder=3)
            for dx in (-1.15, 1.15):
                ax.add_patch(Circle((bx + dx, SHORE - 0.05), 0.07, fc="#5e523c", zorder=3))
                ax.plot([bx + dx * 0.85, bx + dx], [B[1] - 0.3, SHORE - 0.05], color="#5e523c", lw=0.8, zorder=3)
        ship(ax, *A, "right"); ship(ax, *B, "left")
        ax.text(A[0], A[1] + 0.5, "Vessel A", ha="center", va="bottom", fontsize=10.5, weight="bold", color="#1b2a3a", zorder=6)
        ax.text(B[0], B[1] + 0.5, "Vessel B", ha="center", va="bottom", fontsize=10.5, weight="bold", color="#1b2a3a", zorder=6)
        link(ax, (5.8, 8.45), (A[0] + 0.3, A[1] + 0.95), "d01", active("d01", mode), lab_at=0.5, lab_off=(-0.45, 0.2))
        link(ax, (6.2, 8.45), (B[0] - 0.3, B[1] + 0.95), "d02", active("d02", mode), lab_at=0.5, lab_off=(0.45, 0.2))
        link(ax, (A[0] + 1.2, A[1] + 0.4), (B[0] - 1.2, B[1] + 0.4), "d05", active("d05", mode), rad=-0.45, lab_at=0.5, lab_off=(0, 0.95))
        link(ax, (A[0] + 0.9, A[1] + 0.42), (V[0] - 0.15, V[1] + 2.0), "d06", active("d06", mode), rad=-0.42, lab_at=0.62, lab_off=(0.9, 1.75))
        link(ax, (V[0] + 0.15, V[1] + 2.0), (B[0] + 1.0, B[1] + 0.3), "d09", active("d09", mode), rad=0.55, lab_at=0.5, lab_off=(0.55, 0.55))
fig.tight_layout()
plt.savefig("modes_scene.png", dpi=250, bbox_inches="tight"); plt.close()
print("Saved modes_scene.png")
