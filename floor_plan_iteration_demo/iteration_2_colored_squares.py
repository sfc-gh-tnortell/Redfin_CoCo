import random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

random.seed(42)

ROOM_COLORS = {
    "Owner's Suite": "#6B8EC4",
    "Great Room": "#A8C686",
    "Kitchen": "#F2C572",
    "Dining Room": "#E8A87C",
    "Bath": "#C4A8D4",
    "Bath 2": "#D4A8C4",
    "Walk-In Closet": "#B8B8B8",
    "Bedroom 2": "#7CB8D4",
    "Bedroom 3": "#7CD4B8",
    "Bedroom 4": "#D4CB7C",
    "Laundry": "#D4D4D4",
    "Foyer": "#E8D8C8",
    "Garage": "#C8C8C8",
    "Porch": "#D8E8D8",
    "Powder": "#E0C8E0",
}


def draw_room(ax, x, y, w, h, name, color):
    ax.add_patch(patches.Rectangle((x, y), w, h, linewidth=2, edgecolor="black", facecolor=color))
    fs = max(min(w * 0.4, h * 0.4, 8.0), 4.0)
    ax.text(x + w / 2, y + h / 2 + fs * 0.06, name, ha="center", va="center",
            fontsize=fs, fontweight="bold", color="#333333")
    ax.text(x + w / 2, y + h / 2 - fs * 0.12, f"{w:.0f}' x {h:.0f}'", ha="center", va="center",
            fontsize=fs * 0.65, color="#555555")


def generate(beds=4, baths=2.5, sqft=2800, has_garage=True):
    fig, ax = plt.subplots(figsize=(11, 10))
    fig.patch.set_facecolor("white")

    sc = max(0.7, min(1.4, (sqft / 2200) ** 0.5))

    row1_h = 18 * sc
    row2_h = 8 * sc
    row3_h = 15 * sc

    left_w = 18 * sc
    mid_w = 20 * sc
    right_w = 16 * sc
    total_w = left_w + mid_w + right_w

    garage_w = 26 * sc if has_garage else 0
    garage_h = 22 * sc if has_garage else 0
    ox = (garage_w + 1) if has_garage else 0

    x0 = ox
    x1 = ox + left_w
    x2 = ox + left_w + mid_w
    x3 = ox + total_w
    y0 = 0
    y1 = row3_h
    y2 = row3_h + row2_h
    y3 = row3_h + row2_h + row1_h

    draw_room(ax, x0, y2, left_w, row1_h, "Owner's Suite", ROOM_COLORS["Owner's Suite"])
    draw_room(ax, x1, y2, mid_w, row1_h, "Great Room", ROOM_COLORS["Great Room"])

    k_h = row1_h * 0.55
    draw_room(ax, x2, y3 - k_h, right_w, k_h, "Kitchen", ROOM_COLORS["Kitchen"])
    d_h = row1_h - k_h
    draw_room(ax, x2, y2, right_w, d_h, "Dining Room", ROOM_COLORS["Dining Room"])

    bath1_w = left_w * 0.5
    draw_room(ax, x0, y1, bath1_w, row2_h, "Bath", ROOM_COLORS["Bath"])
    wic_w = left_w - bath1_w
    draw_room(ax, x0 + bath1_w, y1, wic_w, row2_h, "Walk-In\nCloset", ROOM_COLORS["Walk-In Closet"])

    bed2_h = row3_h * 0.6
    draw_room(ax, x2, y0, right_w, bed2_h, "Bedroom 2", ROOM_COLORS["Bedroom 2"])
    draw_room(ax, x2, y1, right_w, row2_h, "Bath 2", ROOM_COLORS["Bath 2"])
    bed3_h = row3_h - bed2_h
    draw_room(ax, x2, y0 + bed2_h, right_w, bed3_h, "Bedroom 3", ROOM_COLORS["Bedroom 3"])

    extra_beds = max(beds - 3, 0)
    if extra_beds > 0:
        eb_w = (left_w + mid_w) / extra_beds
        for i in range(extra_beds):
            draw_room(ax, x0 + i * eb_w, y0, eb_w, row3_h,
                      f"Bedroom {i + 4}", ROOM_COLORS.get(f"Bedroom {i + 4}", "#D4CB7C"))
    else:
        hall_w = left_w + mid_w
        draw_room(ax, x0, y0, hall_w, row3_h, "Hall / Flex", "#E0E0E0")

    uw = mid_w / 3
    draw_room(ax, x1, y1, uw, row2_h, "Laundry", ROOM_COLORS["Laundry"])
    draw_room(ax, x1 + uw, y1, uw, row2_h, "Powder", ROOM_COLORS["Powder"])
    draw_room(ax, x1 + 2 * uw, y1, uw, row2_h, "Storage", "#D0D0D0")

    foyer_w = 8
    foyer_h = 6
    fx = x1 + (mid_w - foyer_w) / 2
    draw_room(ax, fx, y1 - foyer_h, foyer_w, foyer_h, "Foyer", ROOM_COLORS["Foyer"])

    if has_garage:
        draw_room(ax, 0, y0, garage_w, garage_h, "2-Bay Garage", ROOM_COLORS["Garage"])

    porch_w = min(16, total_w * 0.35)
    porch_h = 4.5
    draw_room(ax, ox + (total_w - porch_w) / 2, -porch_h, porch_w, porch_h, "Porch", ROOM_COLORS["Porch"])

    pad = 4
    ax.set_xlim(-pad, x3 + pad)
    ax.set_ylim(-porch_h - pad, y3 + pad + 8)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.suptitle("11371 Elm Ave, Tacoma, WA 98403", fontsize=12, fontweight="bold", y=0.97)

    return fig


fig = generate(beds=4, baths=2.5, sqft=2800, has_garage=True)
out = "/Users/tnortell/Documents/GitHub/Redfin_CoCo/floor_plan_iteration_demo/sample_iteration_2.png"
fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig)
print(f"Saved colored-squares floor plan to {out}")
