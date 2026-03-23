import pandas as pd
import pydeck as pdk
import streamlit as st
from snowflake.snowpark.context import get_active_session

session = get_active_session()

st.markdown(
    """<style>
    .block-container {max-width:95% !important; padding-left:1rem !important; padding-right:1rem !important;}
    </style>""",
    unsafe_allow_html=True,
)

st.title("Redfin Real Estate Dashboard")
st.caption("WA · OR · CA  |  Interactive Property Search & Market Analytics")

def price_fmt(v):
    if v is None or pd.isna(v):
        return "N/A"
    if v >= 1_000_000:
        return f"${v/1_000_000:,.2f}M"
    if v >= 1_000:
        return f"${v/1_000:,.0f}K"
    return f"${v:,.0f}"

STATUS_COLORS = {"Active": "#22AA22", "Pending": "#FFA500", "Sold": "#DC143C"}

st.sidebar.header("Filters")
active_tab = st.sidebar.radio("Section", ["For Sale", "Rentals", "Market Trends"], key="nav")

if active_tab == "For Sale":
    st.sidebar.subheader("Sales Filters")
    states = st.sidebar.multiselect("State", ["WA", "OR", "CA"], default=["WA", "OR", "CA"], key="s_state")
    status_filter = st.sidebar.multiselect("Status", ["Active", "Pending", "Sold"], default=["Active"], key="s_status")
    price_range = st.sidebar.slider("Price ($)", 0, 5_000_000, (100_000, 2_000_000), step=25_000, format="$%d", key="s_price")
    beds_min = st.sidebar.selectbox("Min Beds", [0, 1, 2, 3, 4, 5], index=0, key="s_beds")
    baths_min = st.sidebar.selectbox("Min Baths", [0.0, 1.0, 1.5, 2.0, 2.5, 3.0], index=0, key="s_baths")
    prop_types = st.sidebar.multiselect("Property Type", [
        "Single Family Residential", "Condo/Co-op", "Townhouse",
        "Multi-Family (2-4 Unit)", "Manufactured/Mobile"
    ], key="s_ptype")
    search_addr = st.sidebar.text_input("Search address or keyword", key="s_addr", placeholder="e.g. 123 Main St or Seattle")
    sqft_range = st.sidebar.slider("Sq Ft", 0, 10_000, (0, 10_000), step=100, key="s_sqft")
    year_range = st.sidebar.slider("Year Built", 1900, 2026, (1900, 2026), key="s_year")
    features = st.sidebar.multiselect("Features", ["Pool", "View", "Garage", "Waterfront", "New Construction"], key="s_feat")

    where = ["1=1"]
    if states:
        where.append(f"STATE_CODE IN ({','.join(chr(39)+s+chr(39) for s in states)})")
    if status_filter:
        where.append(f"SEARCH_STATUS IN ({','.join(chr(39)+s+chr(39) for s in status_filter)})")
    where.append(f"LIST_PRICE BETWEEN {price_range[0]} AND {price_range[1]}")
    where.append(f"NUM_BEDROOMS >= {beds_min}")
    where.append(f"NUM_BATHROOMS >= {baths_min}")
    if prop_types:
        where.append(f"PROPERTY_TYPE IN ({','.join(chr(39)+p+chr(39) for p in prop_types)})")
    if search_addr:
        safe = search_addr.replace("'", "''")
        where.append(f"(UPPER(FULL_ADDRESS) LIKE UPPER('%{safe}%') OR UPPER(CITY) LIKE UPPER('%{safe}%'))")
    if sqft_range != (0, 10_000):
        where.append(f"APPROX_SQ_FT BETWEEN {sqft_range[0]} AND {sqft_range[1]}")
    if year_range != (1900, 2026):
        where.append(f"YEAR_BUILT BETWEEN {year_range[0]} AND {year_range[1]}")
    feat_map = {"Pool": "HAS_POOL", "View": "HAS_VIEW", "Garage": "HAS_GARAGE", "Waterfront": "IS_ON_WATERFRONT", "New Construction": "IS_NEW_CONSTRUCTION"}
    for f in features:
        where.append(f"{feat_map[f]} = TRUE")

    @st.cache_data(ttl=120)
    def load_sales(w):
        return session.sql(f"""
            SELECT LISTING_ID, FULL_ADDRESS, CITY, COUNTY, STATE_CODE, ZIP,
                   LIST_PRICE, SALE_PRICE, ORIGINAL_PRICE, NUM_BEDROOMS, NUM_BATHROOMS,
                   APPROX_SQ_FT, LOT_SQ_FT, YEAR_BUILT, NUM_STORIES, PROPERTY_TYPE,
                   SEARCH_STATUS, LATITUDE, LONGITUDE, PRICE_PER_SQ_FT,
                   HAS_POOL, HAS_VIEW, HAS_GARAGE, IS_ON_WATERFRONT, IS_NEW_CONSTRUCTION,
                   HAS_FLOOR_PLAN, HAS_VIRTUAL_TOUR, NUM_PICTURES, PROPERTY_TAX,
                   LISTING_BROKER_NAME, LISTING_AGENT_NAME,
                   LISTING_DATE, SALE_DATE, DESCRIPTION,
                   DATEDIFF('day', LISTING_DATE, COALESCE(SALE_DATE, OFF_MARKET_DATE, CURRENT_DATE())) AS DAYS_ON_MARKET
            FROM REDFIN_DEMO.ODS.LISTINGS
            WHERE {w}
            ORDER BY LISTING_DATE DESC
            LIMIT 5000
        """).to_pandas()

    df = load_sales(" AND ".join(where))

    if df.empty:
        st.warning("No listings match your filters. Try broadening your search.")
    else:
        k1, k2, k3 = st.columns(3)
        total = len(df)
        active = (df["SEARCH_STATUS"] == "Active").sum()
        sold = (df["SEARCH_STATUS"] == "Sold").sum()
        k1.metric("Total Results", f"{total:,}")
        k2.metric("Active / Sold", f"{active:,} / {sold:,}")
        k3.metric("Median Price", price_fmt(df["LIST_PRICE"].median()))
        k4, k5 = st.columns(2)
        k4.metric("Median $/sqft", f"${df['PRICE_PER_SQ_FT'].median():,.0f}" if df["PRICE_PER_SQ_FT"].notna().any() else "N/A")
        k5.metric("Avg Days on Market", f"{df['DAYS_ON_MARKET'].mean():,.0f}")

        st.divider()

        addr_list = df["FULL_ADDRESS"].tolist()
        selected_addr = st.selectbox(
            "Select a listing to view details & zoom map",
            options=["(none)"] + addr_list,
            key="s_select",
        )

        sel_lat = None
        sel_lon = None
        if selected_addr and selected_addr != "(none)":
            sel_row = df[df["FULL_ADDRESS"] == selected_addr].iloc[0]
            if pd.notna(sel_row.get("LATITUDE")) and pd.notna(sel_row.get("LONGITUDE")):
                sel_lat = float(sel_row["LATITUDE"])
                sel_lon = float(sel_row["LONGITUDE"])

        map_df = df.dropna(subset=["LATITUDE", "LONGITUDE"]).copy()
        if not map_df.empty:
            color_r = {"Active": 34, "Pending": 255, "Sold": 220}
            color_g = {"Active": 170, "Pending": 165, "Sold": 20}
            color_b = {"Active": 34, "Pending": 0, "Sold": 60}
            pdk_df = pd.DataFrame({
                "LAT": map_df["LATITUDE"].astype(float),
                "LON": map_df["LONGITUDE"].astype(float),
                "R": map_df["SEARCH_STATUS"].map(color_r).fillna(136).astype(int),
                "G": map_df["SEARCH_STATUS"].map(color_g).fillna(136).astype(int),
                "B": map_df["SEARCH_STATUS"].map(color_b).fillna(136).astype(int),
                "FULL_ADDRESS": map_df["FULL_ADDRESS"].astype(str),
                "CITY": map_df["CITY"].astype(str),
                "STATE_CODE": map_df["STATE_CODE"].astype(str),
                "ZIP": map_df["ZIP"].astype(str),
                "PRICE_LABEL": map_df["LIST_PRICE"].apply(price_fmt),
                "BEDS": map_df["NUM_BEDROOMS"].fillna(0).astype(int).astype(str),
                "BATHS": map_df["NUM_BATHROOMS"].fillna(0).astype(str),
                "SQFT": map_df["APPROX_SQ_FT"].fillna(0).astype(int).apply(lambda x: f"{x:,}"),
                "DOM": map_df["DAYS_ON_MARKET"].fillna(0).astype(int).astype(str),
                "SEARCH_STATUS": map_df["SEARCH_STATUS"].astype(str),
                "PROPERTY_TYPE": map_df["PROPERTY_TYPE"].astype(str),
            })

            layer = pdk.Layer(
                "ScatterplotLayer",
                data=pdk_df,
                get_position='[LON, LAT]',
                get_color='[R, G, B]',
                get_radius=50,
                radius_min_pixels=4,
                radius_max_pixels=12,
                pickable=True,
            )
            if sel_lat is not None:
                view = pdk.ViewState(latitude=sel_lat, longitude=sel_lon, zoom=15, height=700)
            else:
                view = pdk.ViewState(
                    latitude=float(pdk_df["LAT"].mean()),
                    longitude=float(pdk_df["LON"].mean()),
                    zoom=6,
                    height=700,
                )
            tooltip = {
                "html": "<b>{FULL_ADDRESS}</b><br>"
                        "{CITY}, {STATE_CODE} {ZIP}<br>"
                        "<b>{PRICE_LABEL}</b> | {BEDS} bd | {BATHS} ba | {SQFT} sqft<br>"
                        "Status: {SEARCH_STATUS} | {DOM} DOM | {PROPERTY_TYPE}",
                "style": {"backgroundColor": "#1a1a2e", "color": "white", "fontSize": "13px", "padding": "8px"},
            }
            st.pydeck_chart(pdk.Deck(
                map_style=None,
                initial_view_state=view,
                layers=[layer],
                tooltip=tooltip,
            ))
            st.caption("Hover over a point for details. Colors: :green[Active] :orange[Pending] :red[Sold]")

        st.divider()
        st.subheader("Listing Detail")

        if selected_addr and selected_addr != "(none)":
            sel = sel_row
            dc1, dc2 = st.columns([3, 2])
            with dc1:
                st.markdown(f"### {sel['FULL_ADDRESS']}")
                st.caption(f"{sel['CITY']}, {sel['STATE_CODE']} {sel['ZIP']} | {sel['COUNTY']} County")
                st.markdown(
                    f"**{sel['NUM_BEDROOMS']:.0f}** bd | **{sel['NUM_BATHROOMS']}** ba | "
                    f"**{sel['APPROX_SQ_FT']:,}** sqft | **{sel['NUM_STORIES']:.0f}** stories"
                )
                st.markdown(
                    f"Built **{sel['YEAR_BUILT']:.0f}** | Lot **{sel['LOT_SQ_FT']:,}** sqft | "
                    f"**${sel['PRICE_PER_SQ_FT']:,.0f}**/sqft | **{sel['DAYS_ON_MARKET']:.0f}** days on market"
                )
                st.markdown(f"**Type:** {sel['PROPERTY_TYPE']}")
                tags = []
                if sel.get("HAS_POOL"): tags.append("Pool")
                if sel.get("HAS_VIEW"): tags.append("View")
                if sel.get("HAS_GARAGE"): tags.append("Garage")
                if sel.get("IS_ON_WATERFRONT"): tags.append("Waterfront")
                if sel.get("IS_NEW_CONSTRUCTION"): tags.append("New Build")
                if sel.get("HAS_VIRTUAL_TOUR"): tags.append("3D Tour")
                if tags:
                    st.markdown("**Features:** " + " | ".join(tags))
                if pd.notna(sel.get("LISTING_AGENT_NAME")):
                    st.caption(f"Agent: {sel['LISTING_AGENT_NAME']} | {sel.get('LISTING_BROKER_NAME', '')}")
                if pd.notna(sel.get("DESCRIPTION")) and sel["DESCRIPTION"]:
                    st.markdown(f"_{sel['DESCRIPTION']}_")
            with dc2:
                status_colors = {"Active": "green", "Pending": "orange", "Sold": "red"}
                st.markdown(f"## {price_fmt(sel['LIST_PRICE'])}")
                st.markdown(f":{status_colors.get(sel['SEARCH_STATUS'], 'gray')}[**{sel['SEARCH_STATUS']}**]")
                if sel["SEARCH_STATUS"] == "Sold" and pd.notna(sel.get("SALE_PRICE")):
                    diff = sel["SALE_PRICE"] - sel["LIST_PRICE"]
                    pct = diff / sel["LIST_PRICE"] * 100 if sel["LIST_PRICE"] else 0
                    st.markdown(f"Sold **{price_fmt(sel['SALE_PRICE'])}** ({pct:+.1f}%)")
                if pd.notna(sel.get("ORIGINAL_PRICE")) and sel["ORIGINAL_PRICE"] > sel["LIST_PRICE"]:
                    reduction = sel["ORIGINAL_PRICE"] - sel["LIST_PRICE"]
                    st.caption(f"~~{price_fmt(sel['ORIGINAL_PRICE'])}~~ (-{price_fmt(reduction)})")
                if pd.notna(sel.get("PROPERTY_TAX")) and sel["PROPERTY_TAX"] > 0:
                    st.caption(f"Property Tax: ${sel['PROPERTY_TAX']:,.0f}/yr")

            if sel.get("HAS_FLOOR_PLAN"):
                fp_result = session.sql(f"""
                    SELECT GET_PRESIGNED_URL(@REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES, IMAGE_FILE, 3600) AS IMG_URL,
                           FLOOR_PLAN_TYPE, TOTAL_SQ_FT AS FP_SQFT, NUM_BEDROOMS AS FP_BEDS, NUM_BATHROOMS AS FP_BATHS
                    FROM REDFIN_DEMO.ODS.FLOOR_PLAN_CONTENT
                    WHERE LISTING_ID = {int(sel['LISTING_ID'])} AND IMAGE_FILE IS NOT NULL
                    LIMIT 1
                """).to_pandas()
                if not fp_result.empty and fp_result.iloc[0]["IMG_URL"]:
                    fp = fp_result.iloc[0]
                    st.markdown("---")
                    st.markdown(f"**Floor Plan** -- {fp['FLOOR_PLAN_TYPE']} | {fp['FP_BEDS']:.0f} bd / {fp['FP_BATHS']} ba | {fp['FP_SQFT']:,} sqft")
                    st.image(fp["IMG_URL"], use_column_width=True)

        st.divider()

        sc1, sc2 = st.columns([3, 1])
        with sc1:
            sort_col = st.selectbox("Sort by", ["LIST_PRICE", "DAYS_ON_MARKET", "APPROX_SQ_FT", "PRICE_PER_SQ_FT", "NUM_BEDROOMS", "YEAR_BUILT"], key="s_sort")
        with sc2:
            sort_asc = st.checkbox("Ascending", value=False, key="s_asc")
        sorted_df = df.sort_values(sort_col, ascending=sort_asc, na_position="last")

        page_size = 12
        total_pages = max(1, (len(sorted_df) + page_size - 1) // page_size)
        page = st.number_input("Page", min_value=1, max_value=total_pages, value=1, key="s_page")
        page_df = sorted_df.iloc[(page - 1) * page_size : page * page_size]
        st.caption(f"Showing {(page-1)*page_size+1} to {min(page*page_size, len(sorted_df))} of {len(sorted_df)} listings")

        for _, row in page_df.iterrows():
            with st.container():
                c1, c2, c3 = st.columns([3, 2, 1])
                with c1:
                    st.markdown(f"**{row['FULL_ADDRESS']}**")
                    st.caption(f"{row['CITY']}, {row['STATE_CODE']} {row['ZIP']} | {row['COUNTY']} County")
                    tags = []
                    if row.get("HAS_POOL"): tags.append("Pool")
                    if row.get("HAS_VIEW"): tags.append("View")
                    if row.get("HAS_GARAGE"): tags.append("Garage")
                    if row.get("IS_ON_WATERFRONT"): tags.append("Waterfront")
                    if row.get("IS_NEW_CONSTRUCTION"): tags.append("New Build")
                    if row.get("HAS_FLOOR_PLAN"): tags.append("Floor Plan")
                    if row.get("HAS_VIRTUAL_TOUR"): tags.append("3D Tour")
                    if tags:
                        st.caption(" | ".join(tags))
                with c2:
                    st.markdown(f"**{row['NUM_BEDROOMS']:.0f}** bd | **{row['NUM_BATHROOMS']}** ba | **{row['APPROX_SQ_FT']:,}** sqft")
                    st.caption(f"Built {row['YEAR_BUILT']:.0f} | {row['NUM_STORIES']:.0f} stories | Lot {row['LOT_SQ_FT']:,} sqft")
                    st.caption(f"${row['PRICE_PER_SQ_FT']:,.0f}/sqft | {row['DAYS_ON_MARKET']:.0f} DOM | {row['NUM_PICTURES']:.0f} photos")
                with c3:
                    status_colors = {"Active": "green", "Pending": "orange", "Sold": "red"}
                    st.markdown(f"### {price_fmt(row['LIST_PRICE'])}")
                    st.markdown(f":{status_colors.get(row['SEARCH_STATUS'], 'gray')}[**{row['SEARCH_STATUS']}**]")
                    if row["SEARCH_STATUS"] == "Sold" and pd.notna(row.get("SALE_PRICE")):
                        diff = row["SALE_PRICE"] - row["LIST_PRICE"]
                        pct = diff / row["LIST_PRICE"] * 100 if row["LIST_PRICE"] else 0
                        st.caption(f"Sold {price_fmt(row['SALE_PRICE'])} ({pct:+.1f}%)")
                    if pd.notna(row.get("ORIGINAL_PRICE")) and row["ORIGINAL_PRICE"] > row["LIST_PRICE"]:
                        reduction = row["ORIGINAL_PRICE"] - row["LIST_PRICE"]
                        st.caption(f"~~{price_fmt(row['ORIGINAL_PRICE'])}~~ (-{price_fmt(reduction)})")

        st.divider()
        st.subheader("Price by City")
        chart_data = df.groupby("CITY").agg(
            Median_Price=("LIST_PRICE", "median"),
            Count=("LISTING_ID", "count")
        ).sort_values("Median_Price", ascending=False).head(25).reset_index()
        st.bar_chart(chart_data, x="CITY", y="Median_Price")

elif active_tab == "Rentals":
    st.sidebar.subheader("Rental Filters")
    r_states = st.sidebar.multiselect("State", ["WA", "OR", "CA"], default=["WA", "OR", "CA"], key="r_state")
    r_rent = st.sidebar.slider("Max Rent", 500, 10_000, 4_000, step=100, key="r_rent")
    r_beds = st.sidebar.selectbox("Min Beds", [0, 1, 2, 3, 4], key="r_beds")
    r_search = st.sidebar.text_input("Search property/city", key="r_search", placeholder="e.g. Portland or Avalon")
    r_pet = st.sidebar.checkbox("Pet-Friendly Only", key="r_pet")

    @st.cache_data(ttl=120)
    def load_rentals(states, rent, beds, search, pet):
        state_list = ",".join(f"'{s}'" for s in states)
        w = [
            f"r.DISPLAY_STATE_OR_PROVINCE IN ({state_list})",
            f"rut.MIN_RENT <= {rent}",
            f"rut.BEDROOMS >= {beds}",
        ]
        if search:
            safe = search.replace("'", "''")
            w.append(f"(UPPER(r.PROPERTY_NAME) LIKE UPPER('%{safe}%') OR UPPER(r.DISPLAY_CITY) LIKE UPPER('%{safe}%') OR UPPER(r.FULL_STREET_ADDRESS) LIKE UPPER('%{safe}%'))")
        if pet:
            w.append("r.PET_POLICIES IS NOT NULL AND r.PET_POLICIES != 'No Pets'")
        return session.sql(f"""
            SELECT r.RENTAL_ID, r.PROPERTY_NAME, r.FULL_STREET_ADDRESS,
                   r.DISPLAY_CITY AS CITY, r.DISPLAY_STATE_OR_PROVINCE AS STATE,
                   r.DISPLAY_POSTAL_CODE AS ZIP, r.STATUS, r.PROPERTY_TYPE,
                   r.MANAGEMENT_COMPANY, r.PET_POLICIES, r.COMMUNITY_AMENITIES,
                   r.YEAR_BUILT, r.APPLICATION_FEE,
                   r.LATITUDE, r.LONGITUDE,
                   rut.UNIT_TYPE_NAME, rut.BEDROOMS, rut.FULL_BATHS,
                   rut.MIN_RENT, rut.MAX_RENT, rut.MIN_SQFT, rut.MAX_SQFT,
                   rut.UNITS_AVAILABLE, rut.DEPOSIT
            FROM REDFIN_DEMO.ODS.RENTALS r
            JOIN REDFIN_DEMO.ODS.RENTAL_UNIT_TYPES rut ON r.RENTAL_ID = rut.RENTAL_ID
            WHERE {' AND '.join(w)}
            ORDER BY rut.MIN_RENT
            LIMIT 5000
        """).to_pandas()

    rdf = load_rentals(tuple(r_states), r_rent, r_beds, r_search, r_pet) if r_states else pd.DataFrame()

    if rdf.empty:
        st.warning("No rentals match your filters.")
    else:
        rk1, rk2, rk3 = st.columns(3)
        rk1.metric("Properties", f"{rdf['RENTAL_ID'].nunique():,}")
        rk2.metric("Median Rent", f"${rdf['MIN_RENT'].median():,.0f}/mo")
        rk3.metric("Units Available", f"{rdf['UNITS_AVAILABLE'].sum():,}")

        st.divider()

        rmap = rdf.drop_duplicates(subset=["RENTAL_ID"]).dropna(subset=["LATITUDE", "LONGITUDE"]).copy()

        r_addr_list = rmap["FULL_STREET_ADDRESS"].tolist() if not rmap.empty else []
        r_selected = st.selectbox(
            "Select a rental to view details & zoom map",
            options=["(none)"] + r_addr_list,
            key="r_select",
        )

        r_sel_lat = None
        r_sel_lon = None
        if r_selected and r_selected != "(none)":
            r_sel_match = rmap[rmap["FULL_STREET_ADDRESS"] == r_selected]
            if not r_sel_match.empty:
                r_sel_row = r_sel_match.iloc[0]
                if pd.notna(r_sel_row.get("LATITUDE")) and pd.notna(r_sel_row.get("LONGITUDE")):
                    r_sel_lat = float(r_sel_row["LATITUDE"])
                    r_sel_lon = float(r_sel_row["LONGITUDE"])
        if not rmap.empty:
            rpdk_df = pd.DataFrame({
                "LAT": rmap["LATITUDE"].astype(float),
                "LON": rmap["LONGITUDE"].astype(float),
                "PROPERTY_NAME": rmap["PROPERTY_NAME"].fillna("Rental Property").astype(str),
                "FULL_STREET_ADDRESS": rmap["FULL_STREET_ADDRESS"].astype(str),
                "CITY": rmap["CITY"].astype(str),
                "STATE": rmap["STATE"].astype(str),
                "ZIP": rmap["ZIP"].astype(str),
                "RENT_LABEL": rmap["MIN_RENT"].fillna(0).apply(lambda x: f"${x:,.0f}/mo"),
                "R_BEDS": rmap["BEDROOMS"].fillna(0).astype(int).astype(str),
                "R_BATHS": rmap["FULL_BATHS"].fillna(0).astype(int).astype(str),
                "PROPERTY_TYPE": rmap["PROPERTY_TYPE"].fillna("").astype(str),
            })

            r_layer = pdk.Layer(
                "ScatterplotLayer",
                data=rpdk_df,
                get_position='[LON, LAT]',
                get_color='[65, 105, 225]',
                get_radius=50,
                radius_min_pixels=4,
                radius_max_pixels=12,
                pickable=True,
            )
            if r_sel_lat is not None:
                r_view = pdk.ViewState(latitude=r_sel_lat, longitude=r_sel_lon, zoom=15, height=700)
            else:
                r_view = pdk.ViewState(
                    latitude=float(rpdk_df["LAT"].mean()),
                    longitude=float(rpdk_df["LON"].mean()),
                    zoom=6,
                    height=700,
                )
            r_tooltip = {
                "html": "<b>{PROPERTY_NAME}</b><br>"
                        "{FULL_STREET_ADDRESS}<br>"
                        "{CITY}, {STATE} {ZIP}<br>"
                        "<b>{RENT_LABEL}</b> | {R_BEDS} bd | {R_BATHS} ba<br>"
                        "{PROPERTY_TYPE}",
                "style": {"backgroundColor": "#1a1a2e", "color": "white", "fontSize": "13px", "padding": "8px"},
            }
            st.pydeck_chart(pdk.Deck(
                map_style=None,
                initial_view_state=r_view,
                layers=[r_layer],
                tooltip=r_tooltip,
            ))
            st.caption("Hover over a point for details.")

        st.divider()
        st.subheader("Rental Detail")

        if r_selected and r_selected != "(none)":
            r_detail_rows = rdf[rdf["FULL_STREET_ADDRESS"] == r_selected]
            if not r_detail_rows.empty:
                first = r_detail_rows.iloc[0]
                dc1, dc2 = st.columns([3, 2])
                with dc1:
                    st.markdown(f"### {first.get('PROPERTY_NAME') or 'Rental Property'}")
                    st.caption(f"{first['FULL_STREET_ADDRESS']} | {first['CITY']}, {first['STATE']} {first['ZIP']}")
                    if pd.notna(first.get("PROPERTY_TYPE")):
                        st.markdown(f"**Type:** {first['PROPERTY_TYPE']}")
                    if pd.notna(first.get("YEAR_BUILT")) and first["YEAR_BUILT"] > 0:
                        st.markdown(f"**Built:** {first['YEAR_BUILT']:.0f}")
                    if pd.notna(first.get("PET_POLICIES")) and first["PET_POLICIES"] != "No Pets":
                        st.markdown(f"**Pets:** {first['PET_POLICIES']}")
                    if pd.notna(first.get("COMMUNITY_AMENITIES")) and first["COMMUNITY_AMENITIES"]:
                        st.markdown(f"**Amenities:** {first['COMMUNITY_AMENITIES']}")
                    if pd.notna(first.get("MANAGEMENT_COMPANY")):
                        st.caption(f"Managed by {first['MANAGEMENT_COMPANY']}")
                with dc2:
                    rent_lo = r_detail_rows["MIN_RENT"].min()
                    rent_hi = r_detail_rows["MAX_RENT"].max()
                    st.markdown(f"## ${rent_lo:,.0f} - ${rent_hi:,.0f}/mo")
                    st.caption(f"{r_detail_rows['UNITS_AVAILABLE'].sum()} units available")
                    if pd.notna(first.get("APPLICATION_FEE")) and first["APPLICATION_FEE"] > 0:
                        st.caption(f"Application fee: ${first['APPLICATION_FEE']:,.0f}")
                    st.caption(f"Status: {first.get('STATUS', 'N/A')}")

                unit_display = r_detail_rows[["UNIT_TYPE_NAME", "BEDROOMS", "FULL_BATHS", "MIN_RENT", "MAX_RENT", "MIN_SQFT", "MAX_SQFT", "UNITS_AVAILABLE", "DEPOSIT"]].copy()
                unit_display.columns = ["Unit Type", "Beds", "Baths", "Min Rent", "Max Rent", "Min SqFt", "Max SqFt", "Avail", "Deposit"]
                st.dataframe(unit_display)
        else:
            st.info("Select a rental from the dropdown above to view details.")

        st.divider()

        sc1, sc2 = st.columns([3, 1])
        with sc1:
            rsort = st.selectbox("Sort by", ["MIN_RENT", "MAX_RENT", "BEDROOMS", "UNITS_AVAILABLE", "MIN_SQFT"], key="r_sort")
        with sc2:
            r_asc = st.checkbox("Ascending", value=True, key="r_asc")
        rsorted = rdf.sort_values(rsort, ascending=r_asc, na_position="last")

        r_page_size = 10
        r_total_pages = max(1, (rdf["RENTAL_ID"].nunique() + r_page_size - 1) // r_page_size)
        r_page = st.number_input("Page", min_value=1, max_value=r_total_pages, value=1, key="r_page")

        unique_ids = rsorted["RENTAL_ID"].unique()
        page_ids = unique_ids[(r_page - 1) * r_page_size : r_page * r_page_size]
        st.caption(f"Showing {(r_page-1)*r_page_size+1} to {min(r_page*r_page_size, len(unique_ids))} of {len(unique_ids)} properties")

        for rid in page_ids:
            rows = rsorted[rsorted["RENTAL_ID"] == rid]
            first = rows.iloc[0]
            with st.container():
                c1, c2 = st.columns([3, 2])
                with c1:
                    st.markdown(f"**{first.get('PROPERTY_NAME') or 'Rental Property'}**")
                    st.caption(f"{first['FULL_STREET_ADDRESS']} | {first['CITY']}, {first['STATE']} {first['ZIP']}")
                    if pd.notna(first.get("PET_POLICIES")) and first["PET_POLICIES"] != "No Pets":
                        st.caption(f"Pets: {first['PET_POLICIES']}")
                    if pd.notna(first.get("MANAGEMENT_COMPANY")):
                        st.caption(f"Managed by {first['MANAGEMENT_COMPANY']}")
                with c2:
                    rent_lo_val = rows["MIN_RENT"].min()
                    rent_hi_val = rows["MAX_RENT"].max()
                    st.markdown(f"### ${rent_lo_val:,.0f} - ${rent_hi_val:,.0f}/mo")
                    st.caption(f"{rows['UNITS_AVAILABLE'].sum()} units available")
                    if pd.notna(first.get("APPLICATION_FEE")) and first["APPLICATION_FEE"] > 0:
                        st.caption(f"App fee: ${first['APPLICATION_FEE']:,.0f}")

                unit_display = rows[["UNIT_TYPE_NAME", "BEDROOMS", "FULL_BATHS", "MIN_RENT", "MAX_RENT", "MIN_SQFT", "MAX_SQFT", "UNITS_AVAILABLE", "DEPOSIT"]].copy()
                unit_display.columns = ["Unit Type", "Beds", "Baths", "Min Rent", "Max Rent", "Min SqFt", "Max SqFt", "Avail", "Deposit"]
                st.dataframe(unit_display)

elif active_tab == "Market Trends":
    st.subheader("Sales Market Snapshot")

    st.sidebar.subheader("Market Filters")
    ms_state = st.sidebar.multiselect("Filter State", ["WA", "OR", "CA"], default=["WA", "OR", "CA"], key="m_state")

    @st.cache_data(ttl=600)
    def load_sales_summary():
        return session.sql("""
            SELECT STATE_CODE, CITY,
                   COUNT(*) AS TOTAL,
                   SUM(CASE WHEN SEARCH_STATUS='Active' THEN 1 ELSE 0 END) AS ACTIVE,
                   SUM(CASE WHEN SEARCH_STATUS='Sold' THEN 1 ELSE 0 END) AS SOLD,
                   ROUND(MEDIAN(LIST_PRICE)) AS MEDIAN_LIST_PRICE,
                   ROUND(MEDIAN(CASE WHEN SALE_PRICE IS NOT NULL THEN SALE_PRICE END)) AS MEDIAN_SALE_PRICE,
                   ROUND(AVG(PRICE_PER_SQ_FT), 2) AS AVG_PRICE_SQFT,
                   ROUND(AVG(APPROX_SQ_FT)) AS AVG_SQFT,
                   ROUND(AVG(DATEDIFF('day', LISTING_DATE, COALESCE(SALE_DATE, OFF_MARKET_DATE, CURRENT_DATE())))) AS AVG_DOM
            FROM REDFIN_DEMO.ODS.LISTINGS
            GROUP BY STATE_CODE, CITY
            ORDER BY TOTAL DESC
        """).to_pandas()

    summary = load_sales_summary()
    if not summary.empty:
        agg1, agg2, agg3, agg4 = st.columns(4)
        agg1.metric("Total Listings", f"{summary['TOTAL'].sum():,}")
        agg2.metric("Active Listings", f"{summary['ACTIVE'].sum():,}")
        agg3.metric("Sold Listings", f"{summary['SOLD'].sum():,}")
        agg4.metric("Markets", f"{len(summary):,}")

        filtered = summary[summary["STATE_CODE"].isin(ms_state)] if ms_state else summary

        display_summary = filtered.rename(columns={
            "STATE_CODE": "State", "CITY": "City", "TOTAL": "Total",
            "ACTIVE": "Active", "SOLD": "Sold", "MEDIAN_LIST_PRICE": "Median List $",
            "MEDIAN_SALE_PRICE": "Median Sale $", "AVG_PRICE_SQFT": "Avg $/sqft",
            "AVG_SQFT": "Avg SqFt", "AVG_DOM": "Avg DOM",
        })
        st.dataframe(display_summary)

        st.subheader("Median Price by City")
        top_cities = filtered.nlargest(30, "TOTAL")
        st.bar_chart(top_cities.set_index("CITY")["MEDIAN_LIST_PRICE"])

    st.divider()
    st.subheader("Rental Market Trends")

    @st.cache_data(ttl=600)
    def load_rental_aggs():
        return session.sql("""
            SELECT PERIOD_BEGIN, REGION_NAME, STATE_CODE, BEDROOMS,
                   MEDIAN_ASKING_RENT, MEDIAN_ASKING_RENT_YOY,
                   MEDIAN_ASKING_RENT_PPSF, COUNT_NEW_LISTINGS
            FROM REDFIN_DEMO.RA.RENTAL_AGGREGATES
            WHERE REGION_TYPE = 'city'
            ORDER BY PERIOD_BEGIN
        """).to_pandas()

    agg_df = load_rental_aggs()
    if not agg_df.empty:
        trend_city = st.sidebar.selectbox("City", sorted(agg_df["REGION_NAME"].unique()), key="m_city")
        trend_beds = st.sidebar.selectbox("Bedrooms", sorted(agg_df["BEDROOMS"].unique()), key="m_beds")

        city_data = agg_df[(agg_df["REGION_NAME"] == trend_city) & (agg_df["BEDROOMS"] == trend_beds)].sort_values("PERIOD_BEGIN")
        if not city_data.empty:
            ch1, ch2 = st.columns(2)
            with ch1:
                st.line_chart(city_data.set_index("PERIOD_BEGIN")["MEDIAN_ASKING_RENT"])
                st.caption("Median Asking Rent Over Time")
            with ch2:
                if city_data["MEDIAN_ASKING_RENT_YOY"].notna().any():
                    st.line_chart(city_data.set_index("PERIOD_BEGIN")["MEDIAN_ASKING_RENT_YOY"])
                    st.caption("YoY Rent Change (%)")

            latest = city_data.iloc[-1]
            lc1, lc2, lc3 = st.columns(3)
            lc1.metric("Current Median Rent", f"${latest['MEDIAN_ASKING_RENT']:,.0f}" if pd.notna(latest["MEDIAN_ASKING_RENT"]) else "N/A")
            lc2.metric("YoY Change", f"{latest['MEDIAN_ASKING_RENT_YOY']:+.1f}%" if pd.notna(latest["MEDIAN_ASKING_RENT_YOY"]) else "N/A")
            lc3.metric("New Listings", f"{latest['COUNT_NEW_LISTINGS']:,.0f}" if pd.notna(latest["COUNT_NEW_LISTINGS"]) else "N/A")
