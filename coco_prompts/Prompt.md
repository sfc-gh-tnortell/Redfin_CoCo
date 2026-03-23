SUMMARY
You will create and end to end Agent and Snowflake Intelligence Demo for an real estate and rental company like Redfin.  The goal of the demo is to answer questions about houses, rentals and sales to get an idea of their property portfolio, performance based on region or zip code and ability to analyze housing characteristics.  We want to build out synthetic data but with real addresses and then generate unstructured floor plans.

Each of these data points will be stored in their native formats (structrued or unstructured) and will be consumed from within Snowflake Intelligence through Agents as well as a summary dashboard in streamlit.

For all steps write them into a file structure including DDL, data generated etc. so that I could reproduce this on my own in a different account. 

REQUIREMENTS
1. Create a database and various schemas using the /Source_Table_DDLs/redfin_source_ddl.rtf as reference.  This is the basis for information about houses and rentals.  You do not need every field.  Fill out enough to have a full picture of a house, listings, and user search history.  This should be scoped to listings in Washington, Oregon and California.  Make the dataset relevent to the total number of listings in a state.  For example Washington has roughly 24,000 to 27,000 total listings so create a subset, roughly 25%, of that for each state. 
2. Create floor plans for 10% of the total listings created in step 1 and store them in a directory enabled internal stage which maps to the listings and housing characteristics.  Use the floor plan picture in the referenced link.
3. Create a streamlit dashboard that maps the listings by their address and gives the ability to search and filter to specific zip codes, geo location or metrics about the house.  
4. Create semantic views on top of this data.  These should be modularized so separate them accordingly for the ability to separate rentals, sales listings and Listing visibility metrics like saved search or visits. Use the sample questions section to help structure the semantic views.
5. Create cortex agents for snowflake intelligence. The unstructured data should stay unstructured and be vectorized for cortex search. 

Sample Questions For semantic view creation: sample_agent_questions/Redfin_Cortex_Agent_questions.txt

References:
- For listing information: https://www.redfin.com/WA/Vancouver/10404-NE-22nd-Pl-98686/home/14672068
- Example of listing with floor plan: https://www.redfin.com/WA/Vancouver/Vancouver/Deschutes/home/200609224

---

## IMPLEMENTATION HISTORY

### Session 1: Database, Data Generation, Floor Plans, Analytics Deployment

**Completed Steps:**
1. `scripts/01_setup_database.sql` — Created REDFIN_DEMO database with 3 schemas (ODS, RDW, RA) and 14 tables
2. `scripts/02_generate_data.sql` — Generated synthetic data: 29,250 listings (WA/OR/CA), 3,000 rentals, deals, engagement, visibility profiles, saved searches, rental aggregates
3. `scripts/03_generate_floor_plans.py` — Generated 2,925 text floor plan descriptions stored in `@REDFIN_DEMO.ODS.FLOOR_PLAN_CONTENT`
4. `scripts/03b_generate_floor_plan_images.py` — Generated 2,925 architectural blueprint PNG images (white bg, black walls, dimensions, fixtures, door arcs) stored in `@REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES`
5. `scripts/04_deploy_analytics.sql` — Deployed Streamlit, 3 semantic views, Cortex Search, Cortex Agent
6. `scripts/04a_sales_semantic_view.yaml` — Sales/listings semantic view (full YAML with verified queries)
7. `scripts/04b_rentals_semantic_view.yaml` — Rentals semantic view (full YAML with verified queries)
8. `scripts/04c_engagement_semantic_view.yaml` — Engagement/visibility semantic view (full YAML with verified queries)
9. `streamlit/streamlit_app.py` — Initial SiS dashboard with For Sale, Rentals, Market Trends tabs
10. `streamlit/environment.yml` — pydeck dependency for SiS

### Session 2: Streamlit Enhancements (pydeck maps, layout, interactivity)

**Changes Made:**
- Replaced `st.map()` with **pydeck ScatterplotLayer** maps for both For Sale and Rentals sections
- Moved all filters to **left sidebar** (`st.sidebar.*` widgets) with section-specific filters
- Widened main body via **CSS injection** (`max-width:95%`)
- Added **selectbox above map** for listing selection with **zoom-to-address** (ViewState zoom=15 on select, zoom=6 for overview)
- Fixed map dot scaling: `radius_min_pixels=4, radius_max_pixels=12` for fixed-pixel dots
- Added **Listing Detail** section showing full property info + floor plan image via `GET_PRESIGNED_URL`
- KPIs changed to 3+2 column layout to prevent value truncation
- Attempted `on_select="rerun"` on pydeck (failed in SiS), reverted to selectbox dropdown

**Errors Fixed:**
- `TypeError: vars() argument must have __dict__ attribute` — pydeck needs minimal DataFrames with native types only, string expressions for `get_position`/`get_color`
- `AttributeError: module 'streamlit' has no attribute 'column_config'` — removed, use `df.rename(columns=...)`
- `TypeError: DataFrameSelectorMixin.dataframe() got an unexpected keyword argument 'hide_index'` — removed `hide_index=True`
- `auto_highlight=True` on pydeck layers — not supported in SiS

### Session 3: Rentals parity, semantic view sample values, filter fix

**Changes Made:**
- Added **selectbox + zoom-to-address** to Rentals section (matching For Sale)
- Added **Rental Detail** panel below map with property info, amenities, pet policies, unit type table
- Added **sample_values** to all 3 semantic views from actual data queries:
  - Sales: city, county, zip, listing_broker_name, deal_state_code, primary_market_name, dim_city, dim_state_code (8 dimensions)
  - Rentals: display_city, rental_status, property_type, management_company, pet_policies, unit_type_name, unit_style, unit_type_status, unit_status, agg_bedrooms, frequency, region_name (12 dimensions)
  - Engagement: le_city, le_property_type (2 dimensions)
- Recreated all 3 semantic views via `SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML`
- **Fixed critical caching bug**: `@st.cache_data` function params prefixed with `_` (e.g., `_w`, `_states`) are excluded from cache key in Streamlit, so filter changes were silently ignored. Removed `_` prefix from `load_sales(w)` and `load_rentals(states, rent, beds, search, pet)`
- Fixed deployment path: Streamlit ROOT_LOCATION is `@REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE` (root), NOT `/redfin_dashboard/` subdirectory

---

## SNOWFLAKE ENVIRONMENT

- **Account**: sfsenorthamerica-demo351_aws (FFA14828)
- **Connection**: sfsenorthamerica-demo351_aws
- **User**: TNORTELL
- **Role**: SYSADMIN (ACCOUNTADMIN for grants)
- **Warehouse**: COMPUTE_WH
- **Database**: REDFIN_DEMO
- **Schemas**: ODS (operational), RDW (data warehouse), RA (rental aggregates), ANALYTICS (apps/views)

### Key Objects
- **Streamlit**: `REDFIN_DEMO.ANALYTICS.REDFIN_DASHBOARD` (root: `@REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE`)
- **Semantic Views**: `REDFIN_DEMO.ANALYTICS.SALES_LISTINGS_VIEW`, `RENTALS_VIEW`, `LISTING_ENGAGEMENT_VIEW`
- **Cortex Search**: `REDFIN_DEMO.ANALYTICS.FLOOR_PLAN_SEARCH` (includes IMAGE_FILE, IMAGE_PATH attributes)
- **Cortex Agent**: `SNOWFLAKE_INTELLIGENCE.AGENTS.REDFIN_REAL_ESTATE_AGENT` (4 tools: sales_analyst, rentals_analyst, engagement_analyst, floor_plan_search)
- **Floor Plan Images Stage**: `@REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES` (2,925 PNGs)
- **FLOOR_PLAN_CONTENT columns**: CONTENT_ID, LISTING_ID, FILE_NAME, FILE_PATH, FLOOR_PLAN_TYPE, NUM_FLOORS, TOTAL_SQ_FT, NUM_BEDROOMS, NUM_BATHROOMS, DESCRIPTION, CREATION_DATE, IMAGE_FILE, IMAGE_PATH

### Data Volumes
- 29,250 total listings (WA/OR/CA)
- 2,925 with floor plans (10%)
- 3,000 rental properties
- 2,925 floor plan PNG images

---

## SiS (STREAMLIT IN SNOWFLAKE) LIMITATIONS CATALOG

These were discovered through testing. All are confirmed NOT supported:

| Feature | Error/Behavior | Workaround |
|---|---|---|
| `st.set_page_config()` | Not available | Omit |
| `st.toggle()` | Not available | Use `st.checkbox()` |
| `st.container(border=True)` | Not available | Use `st.container()` without border |
| `plotly` | ModuleNotFoundError | Use `st.bar_chart`, `st.line_chart` |
| External CDN in `components.html()` | CSP blocks | N/A |
| `st.map(latitude=, longitude=, color=, size=)` kwargs | Not supported | Use pydeck |
| `st.column_config` | AttributeError | Use `df.rename(columns=...)` |
| `st.dataframe(hide_index=True)` | TypeError | Omit parameter |
| `on_select="rerun"` on `st.pydeck_chart` | Not supported | Use selectbox dropdown |
| `auto_highlight=True` on pydeck layers | Not supported | Omit |
| pydeck `get_position`/`get_color` as Python lists | `vars() TypeError` | Use STRING expressions: `'[LON, LAT]'` |
| pydeck with complex DataFrame types | `vars() TypeError` | Create minimal DataFrame with native types only |
| `@st.cache_data` params with `_` prefix | Excluded from cache key, filters ignored | Remove `_` prefix from all params |

### pydeck in SiS Recipe
1. Add `environment.yml` to stage root with `pydeck` dependency
2. Create minimal `pd.DataFrame` with ONLY needed columns, all cast to `float`/`int`/`str`
3. Use string expressions: `get_position='[LON, LAT]'`, `get_color='[R, G, B]'`
4. Use `radius_min_pixels`/`radius_max_pixels` for fixed-pixel dot size
5. Dynamic zoom: `ViewState(zoom=15)` when listing selected, `zoom=6` for overview

---

## FILE STRUCTURE

```
Redfin_CoCo/
├── coco_prompts/
│   └── Prompt.md                          # This file
├── sample_agent_questions/
│   └── Redfin_Cortex_Agent_questions.txt  # Sample questions for semantic views
├── Source_Table_DDLs/
│   └── redfin_source_ddl.rtf             # Reference DDL
├── scripts/
│   ├── 01_setup_database.sql             # Database, schemas, 14 tables
│   ├── 02_generate_data.sql              # Synthetic data generation
│   ├── 03_generate_floor_plans.py        # Text floor plan descriptions
│   ├── 03b_generate_floor_plan_images.py # Blueprint PNG generation
│   ├── 04_deploy_analytics.sql           # Deploy Streamlit, semantic views, search, agent
│   ├── 04a_sales_semantic_view.yaml      # Sales semantic view (full YAML)
│   ├── 04b_rentals_semantic_view.yaml    # Rentals semantic view (full YAML)
│   └── 04c_engagement_semantic_view.yaml # Engagement semantic view (full YAML)
└── streamlit/
    ├── streamlit_app.py                  # SiS dashboard (main app)
    └── environment.yml                   # pydeck dependency
```

---

## DEPLOYMENT NOTES

### To redeploy Streamlit:
```sql
PUT file://streamlit/streamlit_app.py @REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE OVERWRITE=TRUE AUTO_COMPRESS=FALSE;
PUT file://streamlit/environment.yml @REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE OVERWRITE=TRUE AUTO_COMPRESS=FALSE;
```
Note: Upload to stage ROOT, not a subdirectory. The Streamlit ROOT_LOCATION is `@REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE`.

### To recreate semantic views:
```sql
CALL SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML('REDFIN_DEMO.ANALYTICS', $$ <yaml content> $$);
```
The YAML files in `scripts/04a-c_*.yaml` are the source of truth. The inline YAML in `04_deploy_analytics.sql` is a simplified version used for initial deployment.

### To recreate Cortex Search:
```sql
CREATE OR REPLACE CORTEX SEARCH SERVICE REDFIN_DEMO.ANALYTICS.FLOOR_PLAN_SEARCH
  ON DESCRIPTION
  ATTRIBUTES LISTING_ID, FILE_NAME, FLOOR_PLAN_TYPE, NUM_FLOORS, TOTAL_SQ_FT, NUM_BEDROOMS, NUM_BATHROOMS, IMAGE_FILE, IMAGE_PATH
  WAREHOUSE = COMPUTE_WH
  TARGET_LAG = '1 day'
AS (SELECT CAST(CONTENT_ID AS VARCHAR) AS CONTENT_ID, LISTING_ID, FILE_NAME, FLOOR_PLAN_TYPE, NUM_FLOORS, TOTAL_SQ_FT, NUM_BEDROOMS, NUM_BATHROOMS, DESCRIPTION, IMAGE_FILE, IMAGE_PATH FROM REDFIN_DEMO.ODS.FLOOR_PLAN_CONTENT);
```

### To recreate Cortex Agent:
See `scripts/04_deploy_analytics.sql` section 4 for the full `CREATE OR REPLACE AGENT` statement. Requires ACCOUNTADMIN for initial grants.
