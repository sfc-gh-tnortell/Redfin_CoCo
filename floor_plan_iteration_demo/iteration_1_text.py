import random

random.seed(42)

room_templates = {
    "living_room": ["Open concept living room with {feature}", "Spacious living area with {feature}"],
    "kitchen": ["Modern kitchen with {feature}", "Gourmet kitchen featuring {feature}"],
    "master_bedroom": ["Master suite with {feature}", "Primary bedroom with {feature}"],
    "bedroom": ["Guest bedroom with {feature}", "Secondary bedroom with {feature}"],
    "bathroom": ["Full bathroom with {feature}", "Updated bathroom featuring {feature}"],
    "garage": ["Attached {size} garage with {feature}"],
}

living_features = ["hardwood floors and natural light", "vaulted ceilings and fireplace", "floor-to-ceiling windows"]
kitchen_features = ["granite countertops and stainless steel appliances", "quartz countertops and island seating", "marble backsplash and double oven"]
bed_features = ["walk-in closet and ensuite bath", "bay window and ample closet space", "ceiling fan and hardwood floors"]
bath_features = ["double vanity and soaking tub", "walk-in shower with glass enclosure", "heated floors and rain showerhead"]
garage_sizes = ["2-car", "3-car", "1-car"]
garage_features = ["built-in storage", "EV charging outlet", "epoxy flooring"]

address = "11371 Elm Ave, Tacoma, WA 98403"
prop_type = "Single Family Residential"
beds, baths, sqft, stories = 4, 2.5, 2800, 2
has_garage, has_pool, has_view = True, False, True
year = 2018
lot = 8500

lines = []
lines.append(f"FLOOR PLAN - {address}")
lines.append("=" * 60)
lines.append(f"Property Type: {prop_type}")
lines.append(f"Location: Tacoma, WA 98403")
lines.append(f"Year Built: {year}")
lines.append(f"Total Square Footage: {sqft:,} sqft")
lines.append(f"Bedrooms: {beds} | Bathrooms: {baths}")
lines.append(f"Stories: {int(stories)}")
lines.append(f"Lot Size: {lot:,} sqft")
lines.append("")

first_floor_pct = random.uniform(0.45, 0.55)
first_sqft = int(sqft * first_floor_pct)
second_sqft = sqft - first_sqft

lines.append("FIRST FLOOR")
lines.append("-----------")
lines.append(f"Approximate area: {first_sqft:,} sqft")
lines.append("")
lines.append(f"  Entry/Foyer: {random.randint(40,80)} sqft")
lr_sqft = random.randint(200, 400)
lines.append(f"  Living Room ({lr_sqft} sqft): {random.choice(room_templates['living_room']).format(feature=random.choice(living_features))}")
k_sqft = random.randint(150, 300)
lines.append(f"  Kitchen ({k_sqft} sqft): {random.choice(room_templates['kitchen']).format(feature=random.choice(kitchen_features))}")
lines.append(f"  Dining Area: {random.randint(100,200)} sqft")
lines.append(f"  Half Bath: {random.randint(25,40)} sqft - Powder room with pedestal sink")
lines.append("")

lines.append("SECOND FLOOR")
lines.append("------------")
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
lines.append("")

gs = random.choice(garage_sizes)
gf = random.choice(garage_features)
lines.append(f"GARAGE: {random.choice(room_templates['garage']).format(size=gs, feature=gf)}")
lines.append(f"VIEWS: Panoramic views from main living areas")
lines.append("")
lines.append("ADDITIONAL FEATURES:")
lines.append("  - Laundry room with full-size washer/dryer hookups")
lines.append("  - Home office/den")

output = "\n".join(lines)
print(output)

with open("/Users/tnortell/Documents/GitHub/Redfin_CoCo/floor_plan_iteration_demo/sample_iteration_1.txt", "w") as f:
    f.write(output)
print("\n\n[Saved to sample_iteration_1.txt]")
