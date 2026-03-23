import os
import json
import random
import tempfile
import snowflake.connector

conn = snowflake.connector.connect(connection_name=os.getenv("SNOWFLAKE_CONNECTION_NAME") or "default")

cur = conn.cursor()
cur.execute("USE WAREHOUSE COMPUTE_WH")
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
print(f"Generating floor plans for {len(listings)} listings...")

room_templates = {
    "living_room": ["Open concept living room with {feature}", "Spacious living area with {feature}", "Cozy living room featuring {feature}"],
    "kitchen": ["Modern kitchen with {feature}", "Gourmet kitchen featuring {feature}", "Updated kitchen with {feature}"],
    "master_bedroom": ["Master suite with {feature}", "Primary bedroom with {feature}", "Large master bedroom featuring {feature}"],
    "bedroom": ["Guest bedroom with {feature}", "Secondary bedroom with {feature}", "Bedroom with {feature}"],
    "bathroom": ["Full bathroom with {feature}", "Updated bathroom featuring {feature}", "Bathroom with {feature}"],
    "garage": ["Attached {size} garage with {feature}", "{size} garage with {feature}"],
    "outdoor": ["{type} with {feature}", "Private {type} featuring {feature}"],
}

living_features = ["hardwood floors and natural light", "vaulted ceilings and fireplace", "built-in shelving and crown molding", "floor-to-ceiling windows", "recessed lighting and accent wall"]
kitchen_features = ["granite countertops and stainless steel appliances", "quartz countertops and island seating", "marble backsplash and double oven", "breakfast bar and walk-in pantry", "gas range and soft-close cabinets"]
bed_features = ["walk-in closet and ensuite bath", "bay window and ample closet space", "ceiling fan and hardwood floors", "large closet and natural light", "built-in desk nook"]
bath_features = ["double vanity and soaking tub", "walk-in shower with glass enclosure", "heated floors and rain showerhead", "marble tile and linen closet", "standalone tub and dual sinks"]
garage_sizes = ["2-car", "3-car", "1-car", "oversized 2-car"]
garage_features = ["built-in storage", "EV charging outlet", "epoxy flooring", "workshop space", "direct house entry"]
outdoor_types = ["backyard", "patio", "deck", "courtyard", "terrace"]
outdoor_features = ["mature landscaping", "built-in BBQ area", "covered seating area", "garden beds and fruit trees", "mountain views", "city views", "water feature"]

tmpdir = tempfile.mkdtemp()
batch_size = 500
batch_num = 0
total_uploaded = 0

for i, row in enumerate(listings):
    data = dict(zip(cols, row))
    lid = data["LISTING_ID"]
    beds = data["NUM_BEDROOMS"] or 3
    baths = data["NUM_BATHROOMS"] or 2
    sqft = data["APPROX_SQ_FT"] or 1800
    stories = data["NUM_STORIES"] or 1
    has_garage = data["HAS_GARAGE"]
    has_pool = data["HAS_POOL"]
    has_view = data["HAS_VIEW"]
    year = data["YEAR_BUILT"] or 2000

    lines = []
    lines.append(f"FLOOR PLAN - {data['FULL_ADDRESS']}")
    lines.append(f"{'='*60}")
    lines.append(f"Property Type: {data['PROPERTY_TYPE']}")
    lines.append(f"Location: {data['CITY']}, {data['STATE_CODE']} {data['ZIP']}")
    lines.append(f"Year Built: {year}")
    lines.append(f"Total Square Footage: {sqft:,} sqft")
    lines.append(f"Bedrooms: {beds} | Bathrooms: {baths}")
    lines.append(f"Stories: {int(stories)}")
    lines.append(f"Lot Size: {data['LOT_SQ_FT']:,} sqft" if data["LOT_SQ_FT"] else "")
    lines.append("")

    if stories >= 2:
        first_floor_pct = random.uniform(0.45, 0.55)
        first_sqft = int(sqft * first_floor_pct)
        second_sqft = sqft - first_sqft

        lines.append("FIRST FLOOR")
        lines.append(f"-----------")
        lines.append(f"Approximate area: {first_sqft:,} sqft")
        lines.append("")
        lines.append(f"  Entry/Foyer: {random.randint(40,80)} sqft")
        lr_sqft = random.randint(200, 400)
        lines.append(f"  Living Room ({lr_sqft} sqft): {random.choice(room_templates['living_room']).format(feature=random.choice(living_features))}")
        k_sqft = random.randint(150, 300)
        lines.append(f"  Kitchen ({k_sqft} sqft): {random.choice(room_templates['kitchen']).format(feature=random.choice(kitchen_features))}")
        lines.append(f"  Dining Area: {random.randint(100,200)} sqft")
        if baths > beds:
            lines.append(f"  Half Bath: {random.randint(25,40)} sqft - Powder room with pedestal sink")
        lines.append("")

        lines.append("SECOND FLOOR")
        lines.append(f"------------")
        lines.append(f"Approximate area: {second_sqft:,} sqft")
        lines.append("")
        mb_sqft = random.randint(200, 400)
        lines.append(f"  Master Bedroom ({mb_sqft} sqft): {random.choice(room_templates['master_bedroom']).format(feature=random.choice(bed_features))}")
        lines.append(f"  Master Bath: {random.randint(60,120)} sqft - {random.choice(room_templates['bathroom']).format(feature=random.choice(bath_features))}")
        for b in range(2, beds + 1):
            b_sqft = random.randint(120, 250)
            lines.append(f"  Bedroom {b} ({b_sqft} sqft): {random.choice(room_templates['bedroom']).format(feature=random.choice(bed_features))}")
        for ba in range(2, int(baths) + 1):
            lines.append(f"  Bathroom {ba}: {random.randint(40,80)} sqft - {random.choice(room_templates['bathroom']).format(feature=random.choice(bath_features))}")
    else:
        lines.append("MAIN FLOOR")
        lines.append(f"-----------")
        lines.append(f"Approximate area: {sqft:,} sqft")
        lines.append("")
        lines.append(f"  Entry/Foyer: {random.randint(30,60)} sqft")
        lr_sqft = random.randint(200, 400)
        lines.append(f"  Living Room ({lr_sqft} sqft): {random.choice(room_templates['living_room']).format(feature=random.choice(living_features))}")
        k_sqft = random.randint(150, 300)
        lines.append(f"  Kitchen ({k_sqft} sqft): {random.choice(room_templates['kitchen']).format(feature=random.choice(kitchen_features))}")
        mb_sqft = random.randint(180, 350)
        lines.append(f"  Master Bedroom ({mb_sqft} sqft): {random.choice(room_templates['master_bedroom']).format(feature=random.choice(bed_features))}")
        lines.append(f"  Master Bath: {random.randint(50,100)} sqft - {random.choice(room_templates['bathroom']).format(feature=random.choice(bath_features))}")
        for b in range(2, beds + 1):
            b_sqft = random.randint(100, 220)
            lines.append(f"  Bedroom {b} ({b_sqft} sqft): {random.choice(room_templates['bedroom']).format(feature=random.choice(bed_features))}")
        for ba in range(2, int(baths) + 1):
            lines.append(f"  Bathroom {ba}: {random.randint(35,70)} sqft - {random.choice(room_templates['bathroom']).format(feature=random.choice(bath_features))}")

    lines.append("")

    if has_garage:
        gs = random.choice(garage_sizes)
        gf = random.choice(garage_features)
        lines.append(f"GARAGE: {random.choice(room_templates['garage']).format(size=gs, feature=gf)}")

    if has_pool:
        lines.append(f"POOL: In-ground {random.choice(['heated','saltwater','chlorine'])} pool, approximately {random.randint(300,800)} sqft")

    if has_view:
        lines.append(f"VIEWS: {random.choice(['Mountain','City skyline','Water','Valley','Forest','Panoramic'])} views from main living areas")

    extras = []
    if random.random() < 0.3:
        extras.append("Laundry room with full-size washer/dryer hookups")
    if random.random() < 0.2:
        extras.append("Home office/den")
    if random.random() < 0.15:
        extras.append("Bonus room/media room")
    if random.random() < 0.1:
        extras.append("Wine cellar")
    if extras:
        lines.append("")
        lines.append("ADDITIONAL FEATURES:")
        for e in extras:
            lines.append(f"  - {e}")

    fname = f"floor_plan_{lid}.txt"
    fpath = os.path.join(tmpdir, fname)
    with open(fpath, "w") as f:
        f.write("\n".join(lines))

    if (i + 1) % batch_size == 0 or i == len(listings) - 1:
        cur.execute(f"PUT 'file://{tmpdir}/floor_plan_*.txt' @REDFIN_DEMO.ODS.FLOOR_PLANS_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
        result = cur.fetchall()
        uploaded = sum(1 for r in result if r[6] == 'UPLOADED')
        total_uploaded += uploaded
        print(f"  Batch {batch_num}: uploaded {uploaded} files (total: {total_uploaded})")
        for f_name in os.listdir(tmpdir):
            os.remove(os.path.join(tmpdir, f_name))
        batch_num += 1

cur.execute("ALTER STAGE REDFIN_DEMO.ODS.FLOOR_PLANS_STAGE REFRESH")
print(f"\nDone! {total_uploaded} floor plan files uploaded to @REDFIN_DEMO.ODS.FLOOR_PLANS_STAGE")
cur.close()
conn.close()
