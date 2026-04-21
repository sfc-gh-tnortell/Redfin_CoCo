import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from textwrap import wrap

BASE = "/Users/tnortell/Documents/GitHub/Redfin_CoCo/floor_plan_iteration_demo"

txt_path = f"{BASE}/sample_iteration_1.txt"
img2_path = f"{BASE}/sample_iteration_2.png"
img3_path = f"{BASE}/sample_iteration_3.png"

with open(txt_path) as f:
    text_content = f.read()

img2 = mpimg.imread(img2_path)
img3 = mpimg.imread(img3_path)

fig = plt.figure(figsize=(22, 10), facecolor="white")
fig.suptitle("Floor Plan Generation: Iterative Development with Agentic Browser",
             fontsize=16, fontweight="bold", y=0.99, color="#1a1a2e")

ax1 = fig.add_subplot(1, 3, 1)
ax1.set_xlim(0, 1)
ax1.set_ylim(0, 1)
ax1.axis("off")
ax1.set_title("Iteration 1: Text-Based\n(Initial approach)", fontsize=11, fontweight="bold",
              color="#2c3e50", pad=12)

lines = text_content.split("\n")[:28]
display_text = "\n".join(lines)
if len(text_content.split("\n")) > 28:
    display_text += "\n..."

ax1.text(0.03, 0.97, display_text, transform=ax1.transAxes, fontsize=5.0,
         verticalalignment="top", fontfamily="monospace",
         bbox=dict(boxstyle="round,pad=0.3", facecolor="#f8f9fa", edgecolor="#dee2e6", alpha=0.9))

ax1.text(0.5, -0.06, "Pure text output\nNo visual representation",
         transform=ax1.transAxes, ha="center", fontsize=8, color="#666", style="italic")

ax2 = fig.add_subplot(1, 3, 2)
ax2.imshow(img2)
ax2.axis("off")
ax2.set_title("Iteration 2: Colored Squares\n(Naive visual attempt)", fontsize=11, fontweight="bold",
              color="#e67e22", pad=12)
ax2.text(0.5, -0.06, "Simple colored rectangles\nNo architectural detail",
         transform=ax2.transAxes, ha="center", fontsize=8, color="#666", style="italic")

ax3 = fig.add_subplot(1, 3, 3)
ax3.imshow(img3)
ax3.axis("off")
ax3.set_title("Iteration 3: Architectural Blueprint\n(After browser reference)", fontsize=11, fontweight="bold",
              color="#27ae60", pad=12)
ax3.text(0.5, -0.06, "Walls, doors, windows, fixtures\nInformed by real Redfin floor plan",
         transform=ax3.transAxes, ha="center", fontsize=8, color="#666", style="italic")

arrow_y = 0.52
fig.text(0.345, arrow_y, "\u2794", fontsize=28, ha="center", va="center", color="#e74c3c", fontweight="bold")
fig.text(0.345, arrow_y - 0.04, "needs\nvisuals", fontsize=7, ha="center", va="top", color="#e74c3c")

fig.text(0.665, arrow_y, "\u2794", fontsize=28, ha="center", va="center", color="#27ae60", fontweight="bold")
fig.text(0.665, arrow_y - 0.04, "agentic\nbrowser", fontsize=7, ha="center", va="top", color="#27ae60",
         fontweight="bold")

fig.text(0.5, 0.01,
         "The agentic browser capability enabled viewing a real Redfin floor plan as reference, "
         "transforming output from colored squares to professional architectural blueprints.",
         ha="center", fontsize=9, color="#555", style="italic")

plt.tight_layout(rect=[0, 0.04, 1, 0.95])
out = f"{BASE}/comparison_all_iterations.png"
fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig)
print(f"Saved comparison to {out}")
