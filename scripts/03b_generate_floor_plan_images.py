import os
import math
import random
import tempfile
import snowflake.connector
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Arc
import numpy as np

conn = snowflake.connector.connect(
    connection_name=os.getenv("SNOWFLAKE_CONNECTION_NAME") or "sfsenorthamerica-demo351_aws"
)
cur = conn.cursor()
cur.execute("USE WAREHOUSE COMPUTE_WH")

DOOR_W = 2.8


def ft_label(feet):
    whole = int(feet)
    inches = int(round((feet - whole) * 12))
    if inches == 12:
        whole += 1
        inches = 0
    return f"{whole}'" if inches == 0 else f"{whole}' {inches}\""


def draw_wall(ax, x1, y1, x2, y2, lw=1.8):
    ax.plot([x1, x2], [y1, y2], color="black", linewidth=lw, solid_capstyle="projecting")


def _split_seg(start, end, gaps):
    segs, cur = [], start
    for gs, ge in sorted(gaps):
        gs, ge = max(gs, start), min(ge, end)
        if cur < gs:
            segs.append((cur, gs))
        cur = max(cur, ge)
    if cur < end:
        segs.append((cur, end))
    return segs


def draw_box(ax, x, y, w, h, doors=None, windows=None, lw=1.8):
    doors, windows = doors or [], windows or []
    for sn, horiz, (sx, sy), (ex, ey) in [
        ("bottom", True, (x, y), (x + w, y)),
        ("top", True, (x, y + h), (x + w, y + h)),
        ("left", False, (x, y), (x, y + h)),
        ("right", False, (x + w, y), (x + w, y + h)),
    ]:
        gaps = []
        for d in doors:
            if d.get("side") == sn:
                o = x if horiz else y
                gaps.append((o + d["pos"], o + d["pos"] + DOOR_W))
        for wi in windows:
            if wi.get("side") == sn:
                o = x if horiz else y
                gaps.append((o + wi["pos"], o + wi["pos"] + wi.get("w", 3.0)))
        for s, e in _split_seg(sx if horiz else sy, ex if horiz else ey, gaps):
            if horiz:
                draw_wall(ax, s, sy, e, sy, lw)
            else:
                draw_wall(ax, sx, s, sx, e, lw)
    for d in doors:
        _door(ax, d, x, y, w, h)
    for wi in windows:
        _win(ax, wi, x, y, w, h)


def _door(ax, d, rx, ry, rw, rh):
    s, p, sw = d["side"], d["pos"], d.get("swing", "in")
    r = DOOR_W
    if s == "bottom":
        cx = rx + p if sw == "in" else rx + p + DOOR_W
        t1, t2 = (0, 90) if sw == "in" else (90, 180)
        ax.add_patch(Arc((cx, ry), r * 2, r * 2, angle=0, theta1=t1, theta2=t2, color="black", lw=0.6, ls="--"))
    elif s == "top":
        ax.add_patch(Arc((rx + p + DOOR_W, ry + rh), r * 2, r * 2, angle=0, theta1=180, theta2=270, color="black", lw=0.6, ls="--"))
    elif s == "left":
        ax.add_patch(Arc((rx, ry + p + DOOR_W), r * 2, r * 2, angle=0, theta1=270, theta2=360, color="black", lw=0.6, ls="--"))
    elif s == "right":
        ax.add_patch(Arc((rx + rw, ry + p), r * 2, r * 2, angle=0, theta1=90, theta2=180, color="black", lw=0.6, ls="--"))


def _win(ax, wi, rx, ry, rw, rh):
    s, p, ww = wi["side"], wi["pos"], wi.get("w", 3.0)
    if s in ("bottom", "top"):
        wx, wy = rx + p, ry if s == "bottom" else ry + rh
        for o in (-0.15, 0.15):
            ax.plot([wx, wx + ww], [wy + o, wy + o], color="black", lw=0.5)
    else:
        wx, wy = (rx if s == "left" else rx + rw), ry + p
        for o in (-0.15, 0.15):
            ax.plot([wx + o, wx + o], [wy, wy + ww], color="black", lw=0.5)


def draw_toilet(ax, cx, cy, s=1.0):
    ax.add_patch(patches.Rectangle((cx - 0.45 * s, cy - 0.3 * s), 0.9 * s, 0.55 * s, lw=0.5, ec="black", fc="white", zorder=3))
    ax.add_patch(patches.Ellipse((cx, cy + 0.35 * s), 1.0 * s, 1.1 * s, lw=0.5, ec="black", fc="white", zorder=3))


def draw_sink(ax, cx, cy, s=1.0):
    ax.add_patch(patches.Rectangle((cx - 0.45 * s, cy - 0.35 * s), 0.9 * s, 0.7 * s, lw=0.4, ec="black", fc="white", zorder=3))
    ax.add_patch(patches.Ellipse((cx, cy), 0.5 * s, 0.4 * s, lw=0.3, ec="black", fc="white", zorder=4))


def draw_tub(ax, x, y, w, h):
    ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", lw=0.6, ec="black", fc="white", zorder=3))
    ax.add_patch(patches.FancyBboxPatch((x + 0.15, y + 0.15), w - 0.3, h - 0.3, boxstyle="round,pad=0.08", lw=0.3, ec="black", fc="white", zorder=4))


def draw_counter(ax, x, y, w, h):
    cw, ch = w * 0.88, min(2.0, h * 0.18)
    cx, cy = x + (w - cw) / 2, y + h - ch - 0.2
    ax.add_patch(patches.Rectangle((cx, cy), cw, ch, lw=0.6, ec="black", fc="white", zorder=3))
    ax.add_patch(patches.Rectangle((cx + cw * 0.55, cy + ch * 0.2), cw * 0.12, ch * 0.6, lw=0.4, ec="black", fc="white", zorder=4))
    ax.add_patch(patches.Rectangle((cx, cy - h * 0.35), min(1.5, w * 0.1), h * 0.35, lw=0.6, ec="black", fc="white", zorder=3))
    if w > 10:
        iw, ih = min(5, cw * 0.32), min(2.0, h * 0.14)
        ax.add_patch(patches.Rectangle((x + (w - iw) / 2, y + h * 0.35), iw, ih, lw=0.6, ec="black", fc="white", zorder=3))


def draw_car(ax, cx, cy):
    cw, ch = 5.0, 8.5
    ax.add_patch(patches.FancyBboxPatch((cx - cw / 2, cy - ch / 2), cw, ch, boxstyle="round,pad=0.3", lw=0.6, ec="#666", fc="white", zorder=3))
    ww, wh = cw * 0.6, ch * 0.18
    wx = cx - ww / 2
    ax.add_patch(patches.FancyBboxPatch((wx, cy + ch * 0.1), ww, wh, boxstyle="round,pad=0.06", lw=0.4, ec="#666", fc="white", zorder=4))
    ax.add_patch(patches.FancyBboxPatch((wx, cy - ch * 0.1 - wh), ww, wh, boxstyle="round,pad=0.06", lw=0.4, ec="#666", fc="white", zorder=4))


def lbl(ax, x, y, w, h, name, dims=True):
    cx, cy = x + w / 2, y + h / 2
    fs = max(min(w * 0.38, h * 0.38, 7.0), 3.5)
    ax.text(cx, cy + fs * 0.07, name, ha="center", va="center", fontsize=fs, fontweight="bold", color="black", zorder=5)
    if dims and w > 4 and h > 4:
        ax.text(cx, cy - fs * 0.13, f"{ft_label(w)} x {ft_label(h)}", ha="center", va="center", fontsize=fs * 0.7, color="black", zorder=5)


def generate(ax, beds, baths, sqft, stories, has_garage, seed):
    random.seed(seed)

    sc = max(0.7, min(1.4, (sqft / 2200) ** 0.5))
    row1_h = random.uniform(17, 21) * sc
    row2_h = random.uniform(7, 9) * sc
    row3_h = random.uniform(14, 17) * sc

    left_w = random.uniform(16, 21) * sc
    mid_w = random.uniform(18, 23) * sc
    right_w = random.uniform(14, 19) * sc
    total_w = left_w + mid_w + right_w

    garage_w = random.uniform(24, 30) * sc if has_garage else 0
    garage_h = random.uniform(20, 24) * sc if has_garage else 0
    ox = (garage_w + 1) if has_garage else 0

    x0, x1, x2, x3 = ox, ox + left_w, ox + left_w + mid_w, ox + total_w
    y0, y1, y2, y3 = 0, row3_h, row3_h + row2_h, row3_h + row2_h + row1_h

    draw_box(ax, x0, y2, left_w, row1_h,
             windows=[{"side": "left", "pos": row1_h * 0.25, "w": row1_h * 0.3},
                      {"side": "top", "pos": left_w * 0.3, "w": left_w * 0.35}])
    lbl(ax, x0, y2, left_w, row1_h, "Owner's Suite")

    draw_box(ax, x1, y2, mid_w, row1_h,
             windows=[{"side": "top", "pos": mid_w * 0.2, "w": mid_w * 0.4}])
    lbl(ax, x1, y2, mid_w, row1_h, "Great Room")

    k_h = row1_h * random.uniform(0.5, 0.6)
    draw_box(ax, x2, y3 - k_h, right_w, k_h,
             windows=[{"side": "right", "pos": k_h * 0.2, "w": k_h * 0.35}])
    draw_counter(ax, x2, y3 - k_h, right_w, k_h)
    lbl(ax, x2, y3 - k_h, right_w, k_h, "Kitchen")

    d_h = row1_h - k_h
    if d_h > 5:
        draw_box(ax, x2, y2, right_w, d_h,
                 windows=[{"side": "right", "pos": d_h * 0.2, "w": d_h * 0.35}])
        lbl(ax, x2, y2, right_w, d_h, "Dining Room")

    bath1_w = left_w * random.uniform(0.45, 0.55)
    draw_box(ax, x0, y1, bath1_w, row2_h,
             doors=[{"side": "right", "pos": row2_h * 0.3}])
    if row2_h > 5:
        draw_tub(ax, x0 + bath1_w - 2.2, y1 + 0.3, 1.9, row2_h * 0.6)
        draw_toilet(ax, x0 + 1.0, y1 + 1.0, s=0.8)
        draw_sink(ax, x0 + 1.0, y1 + row2_h - 1.2, s=0.7)
    lbl(ax, x0, y1, bath1_w, row2_h, "Bath")

    wic_w = left_w - bath1_w
    if wic_w > 3:
        draw_box(ax, x0 + bath1_w, y1, wic_w, row2_h,
                 doors=[{"side": "top", "pos": wic_w * 0.3}])
        lbl(ax, x0 + bath1_w, y1, wic_w, row2_h, "Walk-In\nCloset", dims=False)

    extra_beds = max(beds - 1, 1)

    bed2_w = right_w
    bed2_h = row2_h + row3_h
    bed2_x = x2
    if extra_beds >= 2:
        bed2_h = row3_h * random.uniform(0.55, 0.7)
        draw_box(ax, bed2_x, y0, bed2_w, bed2_h,
                 doors=[{"side": "left", "pos": bed2_h * 0.4}],
                 windows=[{"side": "right", "pos": bed2_h * 0.2, "w": min(4, bed2_h * 0.3)}])
        lbl(ax, bed2_x, y0, bed2_w, bed2_h, "Bedroom 2")

        b2_bath_h = row2_h
        draw_box(ax, x2, y1, right_w, b2_bath_h,
                 doors=[{"side": "left", "pos": b2_bath_h * 0.3}])
        if b2_bath_h > 4:
            draw_tub(ax, x2 + right_w - 2.0, y1 + 0.3, 1.7, b2_bath_h * 0.55)
            draw_toilet(ax, x2 + 1.0, y1 + 0.8, s=0.7)
            draw_sink(ax, x2 + 1.0, y1 + b2_bath_h - 0.8, s=0.6)
        lbl(ax, x2, y1, right_w, b2_bath_h, "Bath 2")

        bed3_h = row3_h - bed2_h
        if bed3_h > 5 and extra_beds >= 2:
            draw_box(ax, bed2_x, y0 + bed2_h, bed2_w, bed3_h,
                     doors=[{"side": "left", "pos": bed3_h * 0.3}],
                     windows=[{"side": "right", "pos": bed3_h * 0.15, "w": min(3.5, bed3_h * 0.3)}])
            lbl(ax, bed2_x, y0 + bed2_h, bed2_w, bed3_h, "Bedroom 3")
    else:
        draw_box(ax, bed2_x, y0, bed2_w, row3_h,
                 doors=[{"side": "left", "pos": row3_h * 0.4}],
                 windows=[{"side": "right", "pos": row3_h * 0.2, "w": min(4, row3_h * 0.3)},
                          {"side": "bottom", "pos": bed2_w * 0.3, "w": bed2_w * 0.3}])
        lbl(ax, bed2_x, y0, bed2_w, row3_h, "Bedroom 2")

        b2_bath_h = row2_h
        draw_box(ax, x2, y1, right_w, b2_bath_h,
                 doors=[{"side": "left", "pos": b2_bath_h * 0.3}])
        if b2_bath_h > 4:
            draw_tub(ax, x2 + right_w - 2.0, y1 + 0.3, 1.7, b2_bath_h * 0.55)
            draw_toilet(ax, x2 + 1.0, y1 + 0.8, s=0.7)
        lbl(ax, x2, y1, right_w, b2_bath_h, "Bath 2")

    if extra_beds >= 3:
        eb_w = (left_w + mid_w) / (extra_beds - 2) if extra_beds > 2 else left_w + mid_w
        for i in range(extra_beds - 2):
            bx = x0 + i * eb_w
            draw_box(ax, bx, y0, eb_w, row3_h,
                     doors=[{"side": "top", "pos": eb_w * 0.4}],
                     windows=[{"side": "left" if i == 0 else "bottom",
                               "pos": (row3_h if i == 0 else eb_w) * 0.3,
                               "w": min(4, (row3_h if i == 0 else eb_w) * 0.3)}])
            lbl(ax, bx, y0, eb_w, row3_h, f"Bedroom {i + 4}")

    util_w_avail = mid_w
    n_util = 2 + (1 if baths != int(baths) else 0)
    uw = util_w_avail / n_util
    ux = x1

    if random.random() < 0.5:
        hw = uw * 0.8
        draw_box(ax, ux, y1, hw, row2_h)
        lbl(ax, ux, y1, hw, row2_h, "HVAC", dims=False)
        ux += hw

    draw_box(ax, ux, y1, uw, row2_h,
             doors=[{"side": "bottom", "pos": uw * 0.3}])
    lbl(ax, ux, y1, uw, row2_h, "Laundry", dims=False)
    ux += uw

    if baths != int(baths):
        pw = uw * 0.85
        draw_box(ax, ux, y1, pw, row2_h,
                 doors=[{"side": "bottom", "pos": pw * 0.3}])
        draw_toilet(ax, ux + pw * 0.35, y1 + 1.0, s=0.7)
        draw_sink(ax, ux + pw * 0.65, y1 + row2_h - 1.0, s=0.6)
        lbl(ax, ux, y1, pw, row2_h, "Powder", dims=False)
        ux += pw

    foyer_w = min(8, mid_w * 0.4)
    foyer_h = min(6, row3_h * 0.35)
    fx = x1 + (mid_w - foyer_w) / 2
    draw_box(ax, fx, y1 - foyer_h, foyer_w, foyer_h,
             doors=[{"side": "bottom", "pos": foyer_w * 0.3, "swing": "out"},
                    {"side": "top", "pos": foyer_w * 0.3}])
    lbl(ax, fx, y1 - foyer_h, foyer_w, foyer_h, "Foyer", dims=False)

    if has_garage:
        draw_box(ax, 0, y0, garage_w, garage_h,
                 doors=[{"side": "bottom", "pos": garage_w * 0.1, "swing": "out"},
                        {"side": "bottom", "pos": garage_w * 0.5, "swing": "out"}])
        n_cars = 2 if garage_w > 20 else 1
        for ci in range(n_cars):
            draw_car(ax, garage_w * (ci + 1) / (n_cars + 1), y0 + garage_h / 2)
        lbl(ax, 0, y0, garage_w, garage_h, f"{'3' if garage_w > 26 else '2'}-Bay Garage")

    porch_w = min(16, total_w * 0.35)
    porch_h = 4.5
    draw_box(ax, ox + (total_w - porch_w) / 2, -porch_h, porch_w, porch_h)
    lbl(ax, ox + (total_w - porch_w) / 2, -porch_h, porch_w, porch_h, "Covered\nPorch", dims=False)

    if random.random() < 0.45:
        pat_w, pat_h = min(10, right_w * 0.7), 6
        draw_box(ax, x2 + (right_w - pat_w) / 2, y3, pat_w, pat_h)
        lbl(ax, x2 + (right_w - pat_w) / 2, y3, pat_w, pat_h, "Patio")

    pad = 4
    ax.set_xlim(-pad, x3 + pad)
    ax.set_ylim(-porch_h - pad, y3 + pad + 8)
    ax.set_aspect("equal")
    ax.axis("off")


cur.execute("""
    SELECT LISTING_ID, PROPERTY_TYPE, FULL_ADDRESS, CITY, STATE_CODE, ZIP,
           NUM_BEDROOMS, NUM_BATHROOMS, APPROX_SQ_FT, YEAR_BUILT, NUM_STORIES,
           HAS_GARAGE, HAS_POOL, HAS_VIEW, IS_ON_WATERFRONT, LOT_SQ_FT
    FROM REDFIN_DEMO.ODS.LISTINGS
    WHERE HAS_FLOOR_PLAN = TRUE
    ORDER BY LISTING_ID
""")
listings = cur.fetchall()
cols = [d[0] for d in cur.description]
print(f"Generating architectural floor plans for {len(listings)} listings...")

cur.execute("""
    CREATE STAGE IF NOT EXISTS REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES
    ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE')
    DIRECTORY = (ENABLE = TRUE)
""")

tmpdir = tempfile.mkdtemp()
batch_size = 100
total_uploaded = 0

for i, row in enumerate(listings):
    data = dict(zip(cols, row))
    lid = data["LISTING_ID"]

    fig, ax = plt.subplots(figsize=(11, 10))
    fig.patch.set_facecolor("white")

    generate(ax,
             beds=data["NUM_BEDROOMS"] or 3,
             baths=data["NUM_BATHROOMS"] or 2,
             sqft=data["APPROX_SQ_FT"] or 1800,
             stories=int(data["NUM_STORIES"] or 1),
             has_garage=data["HAS_GARAGE"],
             seed=lid)

    fig.suptitle(data["FULL_ADDRESS"], fontsize=10, fontweight="bold", y=0.98, color="black")

    fname = f"floor_plan_{lid}.png"
    fpath = os.path.join(tmpdir, fname)
    fig.savefig(fpath, dpi=120, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    if (i + 1) % batch_size == 0 or i == len(listings) - 1:
        cur.execute(f"PUT 'file://{tmpdir}/floor_plan_*.png' @REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
        result = cur.fetchall()
        uploaded = sum(1 for r in result if r[6] == "UPLOADED")
        total_uploaded += uploaded
        print(f"  Batch {(i + 1) // batch_size}: {uploaded} images (total: {total_uploaded}/{len(listings)})")
        for fn in os.listdir(tmpdir):
            os.remove(os.path.join(tmpdir, fn))

cur.execute("ALTER STAGE REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES REFRESH")

cur.execute("ALTER TABLE REDFIN_DEMO.ODS.FLOOR_PLAN_CONTENT ADD COLUMN IF NOT EXISTS IMAGE_FILE VARCHAR")
cur.execute("ALTER TABLE REDFIN_DEMO.ODS.FLOOR_PLAN_CONTENT ADD COLUMN IF NOT EXISTS IMAGE_PATH VARCHAR")

cur.execute("""
    UPDATE REDFIN_DEMO.ODS.FLOOR_PLAN_CONTENT
    SET IMAGE_FILE = 'floor_plan_' || LISTING_ID || '.png',
        IMAGE_PATH = '@REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES/floor_plan_' || LISTING_ID || '.png'
""")
conn.commit()

print(f"\nDone! {total_uploaded} architectural floor plan images uploaded to @REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES")
cur.close()
conn.close()
