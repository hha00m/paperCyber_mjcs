import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams.update({"font.family": "serif", "font.size": 9.5})

fig, ax = plt.subplots(figsize=(7.1, 3.05))
ax.set_xlim(0, 15.2); ax.set_ylim(0, 6.2); ax.axis("off")

def box(x, y, w, h, text, fc="#eaf0f7", ec="#31517a", fs=8.3, lw=1.1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.10",
                                fc=fc, ec=ec, lw=lw))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fs)

def arrow(x1, y1, x2, y2, style="-|>", ls="-", color="#333", lw=1.1):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=11,
                                 lw=lw, color=color, ls=ls,
                                 connectionstyle="arc3,rad=0.0"))

# input stream
box(0.15, 2.55, 2.15, 1.1, "Auth event\n$(t, i, j, e_{ij})$\nsrc$\\to$dst host", fc="#f5efe6", ec="#8a6d3b")
ax.text(1.22, 2.25, "authentication log stream", fontsize=8.2, ha="center", style="italic", color="#555")

# time encoding
box(2.75, 4.35, 2.1, 0.9, "Time encoding\n$\\phi(\\Delta t)$", fc="#eef3ec", ec="#4b7a46")
# message
box(2.75, 2.7, 2.1, 1.0, "Message\n$m_i, m_j$  Eq.(2)", fc="#eaf0f7")
# node id / memory read
box(2.75, 1.05, 2.1, 1.0, "Node memory\n$s_i, s_j$ + id $\\eta$", fc="#f3eaf2", ec="#7a4b74")

# GRU update
box(5.5, 2.7, 2.2, 1.0, "GRU memory\nupdate  Eq.(3)", fc="#f3eaf2", ec="#7a4b74")
# neighbor store
box(5.5, 1.05, 2.2, 1.0, "Recent-\nneighbour\nstore (K)", fc="#f7f7f7", ec="#666")

# attention embedding
box(8.2, 1.85, 2.75, 1.7, "Temporal-graph\nattention\n$z_i, z_j$\nEq.(4)-(5)", fc="#eaf0f7", ec="#31517a", fs=8.6)

# decoder
box(11.5, 2.3, 1.9, 1.0, "Link decoder\n$p_{ij}$  Eq.(6)", fc="#eef3ec", ec="#4b7a46")
# outputs
box(11.4, 4.15, 2.1, 1.0, "Self-sup. loss\n$\\mathcal{L}$  Eq.(7)", fc="#f5efe6", ec="#8a6d3b")
box(11.4, 0.5, 2.1, 1.0, "Anomaly score\n$a_{ij}=1-p_{ij}$", fc="#fbecec", ec="#a44")

# arrows
arrow(2.30, 3.4, 2.75, 4.7)
arrow(2.30, 3.2, 2.75, 3.2)
arrow(2.30, 2.9, 2.75, 1.7)
arrow(4.85, 4.7, 6.0, 3.72, ls=(0,(3,2)))     # time enc -> gru
arrow(4.85, 3.2, 5.5, 3.2)                      # message -> gru
arrow(4.85, 1.55, 5.5, 1.55)                    # memory -> nbr? (id/mem to attn)
arrow(7.7, 3.2, 8.55, 3.1)                       # gru -> attn
arrow(7.7, 1.55, 8.45, 2.1)                      # nbr -> attn
arrow(3.8, 1.05, 3.8, 0.4, style="-"); arrow(3.8, 0.4, 9.55, 0.4, style="-")
arrow(9.55, 0.4, 9.55, 1.85)                      # id/mem skip into attn
arrow(10.95, 2.7, 11.5, 2.8)                    # attn -> decoder
arrow(12.45, 3.3, 12.4, 4.15)                   # decoder -> loss
arrow(12.45, 2.3, 12.4, 1.5)                    # decoder -> anomaly
# memory writeback (dashed feedback)
arrow(6.6, 3.7, 6.6, 5.5, ls=(0,(2,2)), color="#7a4b74", style="-")
ax.text(6.62, 5.62, "write-back $s_i(t)$", fontsize=7.6, ha="center", color="#7a4b74")
arrow(6.6, 5.5, 1.2, 5.5, ls=(0,(2,2)), color="#7a4b74", style="-")
arrow(1.2, 5.5, 1.2, 3.65, ls=(0,(2,2)), color="#7a4b74", style="-|>")

# mark the components the identity-and-recency (ID+R) model removes
from matplotlib.patches import Rectangle
for (x, y, w, h) in [(5.38, 2.58, 2.44, 1.24), (8.08, 1.73, 2.99, 1.94)]:
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec="#c0392b", lw=1.0, ls=(0, (4, 2))))
ax.text(6.6, 2.33, "removed in ID+R", fontsize=7.4, ha="center", color="#c0392b", style="italic")
ax.text(9.57, 4.0, "attention → time-decayed mean in ID+R", fontsize=7.4, ha="center",
        color="#c0392b", style="italic")
plt.tight_layout()
plt.savefig("../figures/fig1_architecture.png", dpi=300, bbox_inches="tight")
print("saved fig1")
