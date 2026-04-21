# Real Estate Intelligence Demo — Build Plan

> Hand this file to Cortex Code in a new session on any Snowflake account. It contains everything needed to build the demo from scratch with no external references.

---

## 1. Project Goal

Build an end-to-end Snowflake Intelligence demo for a real estate company (Redfin-style). The demo covers for-sale listings, rentals, agent performance, buyer propensity-to-buy, and floor plans across Washington, Oregon, and California.

**What gets built:**

- A **Snowflake database** with synthetic but realistic real estate data
- **4 Semantic Views** for Cortex Analyst (text-to-SQL) covering sales, rentals, engagement, and agent activity
- **Cortex Search** on floor plan descriptions + blueprint images
- **Cortex Agent** (Snowflake Intelligence) with 5 tools that routes questions to the right semantic view or search
- **Streamlit in Snowflake (SiS)** interactive dashboard with pydeck maps, filters, and listing detail views
- **ML Classification Model** (propensity-to-buy) trained on buyer interaction data with sentiment features

---

## 2. Before You Start — Questions for the User

> **The agent must ask these questions before executing any build steps.** Use the current Cortex Code connection parameters as defaults where possible.

### 2a. Snowflake Environment

| Question | Default | Notes |
|---|---|---|
| What database name should be used? | `REDFIN_DEMO` | Will be created if it doesn't exist |
| What schemas should be created inside it? | ODS, RDW, RA, ANALYTICS | Can rename, but the plan references these 4 |
| What warehouse should be used? | `<from current connection>` | |
| What role should be used for DDL/data operations? | `<from current connection>` | Needs CREATE DATABASE, CREATE TABLE, CREATE STAGE, etc. |

### 2b. Data Source

| Question | Options |
|---|---|
| Do you have an existing real estate dataset to use? | **Yes** — Point to the database/schema/tables and the agent will adapt the schema, semantic views, and Streamlit queries to your data. Skip Steps 2-5 (data generation) and proceed to Step 6 (sentiment/ML) or Step 7 (analytics layer) depending on what your data contains. |
| | **No** — The agent will generate a full synthetic dataset from scratch (listings, rentals, agents, buyers, activity events). This is the default path described in Steps 2-5. |

If using an existing dataset, the agent should:
1. Run `SHOW TABLES` and `DESCRIBE TABLE` on the provided schema to understand what's available
2. Map existing columns to the data model described in this plan
3. Identify gaps (e.g., no agent/buyer data, no floor plans, no engagement metrics) and ask whether to generate synthetic data for the missing pieces
4. Adapt all downstream objects (semantic views, Streamlit, agent) to use the actual table/column names

---

## 3. Prerequisites

- A Snowflake account with access to:
  - `SNOWFLAKE.CORTEX.SENTIMENT()` (Cortex AI functions)
  - `SNOWFLAKE.CORTEX.COMPLETE()` (for floor plan text generation)
  - `SNOWFLAKE.ML.CLASSIFICATION` (ML classification)
  - `SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML` (semantic views)
  - `CREATE AGENT` (Cortex Agent / Snowflake Intelligence)
  - `CREATE CORTEX SEARCH SERVICE`
  - Streamlit in Snowflake (SiS)
- SYSADMIN role (or equivalent) for DDL and data operations
- ACCOUNTADMIN role (or access to someone with it) for one-time grants in Step 8 — the agent should prompt the user before attempting these
- A warehouse (COMPUTE_WH or similar)

---

## 4. Build Steps

Execute these in order. Each step describes what to create — the agent should generate the SQL/Python/YAML to accomplish it.

### Step 1: Create Database and Schemas

Create the database (default: `REDFIN_DEMO`, or whatever the user specified in section 2a) with 4 schemas:

| Schema | Purpose |
|---|---|
| ODS | Operational Data Store — source tables for listings, rentals, agents, buyers, activity |
| RDW | Reporting Data Warehouse — deal facts and listing dimensions |
| RA | Rental Aggregates — pre-aggregated rental market trend data |
| ANALYTICS | Consumer layer — Streamlit, semantic views, Cortex Search, ML models |

### Step 2: Create Tables

**ODS Schema — Core Listing Tables:**

| Table | Description | Key Columns |
|---|---|---|
| LISTINGS | For-sale residential property listings | LISTING_ID (PK), PROPERTY_ID, PROPERTY_TYPE, SEARCH_STATUS (Active/Pending/Sold), LIST_PRICE, SALE_PRICE, ORIGINAL_PRICE, FULL_ADDRESS, CITY, COUNTY, STATE_CODE, ZIP, LATITUDE, LONGITUDE, NUM_BEDROOMS, NUM_BATHROOMS, APPROX_SQ_FT, YEAR_BUILT, LOT_SQ_FT, PRICE_PER_SQ_FT, LISTING_DATE, SALE_DATE, OFF_MARKET_DATE, HAS_POOL, HAS_VIEW, HAS_GARAGE, IS_ON_WATERFRONT, IS_NEW_CONSTRUCTION, HAS_FLOOR_PLAN, HAS_VIRTUAL_TOUR, LISTING_AGENT_ID, LISTING_AGENT_NAME, LISTING_BROKER_NAME, DESCRIPTION |
| SEARCH_KEYS | Searchable listing attributes | PROPERTY_ID, LISTING_ID, filters for search (price, beds, baths, sqft, features), URL |
| SALE_AND_LISTING_FACTS | Transaction lifecycle events | SALE_AND_LISTING_FACT_ID (PK), PROPERTY_ID, SALE_DATE, SALE_PRICE, LIST_PRICE, LISTING_ADDED_DATE, PENDING_DATE, PRICE_DROP_COUNT |
| VISIBILITY_PROFILES | Listing visibility/quality scores (0-100) | VISIBILITY_PROFILE_ID (PK), DAYS_ON_REDFIN, PRIMARY_PHOTO, ALL_PHOTOS, HOT_HOME, TOUR_INSIGHTS |
| LISTING_ENGAGEMENT | Daily engagement metrics per listing | ENGAGEMENT_ID (PK, autoincrement), LISTING_ID, EVENT_DATE, PAGE_VIEWS, SAVES, SHARES, CONTACT_REQUESTS, VIRTUAL_TOUR_VIEWS, SHOWING_REQUESTS, OFFERS_RECEIVED |
| FLOOR_PLAN_CONTENT | Floor plan metadata + descriptions | CONTENT_ID (PK, autoincrement), LISTING_ID, FILE_NAME, FLOOR_PLAN_TYPE, NUM_FLOORS, TOTAL_SQ_FT, NUM_BEDROOMS, NUM_BATHROOMS, DESCRIPTION, IMAGE_FILE, IMAGE_PATH |

**ODS Schema — Rental Tables:**

| Table | Description | Key Columns |
|---|---|---|
| RENTALS | Rental properties | RENTAL_ID (PK), PROPERTY_NAME, FULL_STREET_ADDRESS, DISPLAY_CITY, DISPLAY_STATE_OR_PROVINCE, DISPLAY_POSTAL_CODE, PROPERTY_TYPE, STATUS, COMMUNITY_AMENITIES, PET_POLICIES, MANAGEMENT_COMPANY, APPLICATION_FEE, LATITUDE, LONGITUDE |
| RENTAL_UNITS | Individual rental units | UNIT_ID (PK), RENTAL_ID, UNIT_TYPE_ID, STATUS, RENT, SQFT, DEPOSIT |
| RENTAL_UNIT_TYPES | Unit type configurations | UNIT_TYPE_ID (PK), RENTAL_ID, UNIT_TYPE_NAME, BEDROOMS, FULL_BATHS, UNITS_AVAILABLE, MIN_RENT, MAX_RENT, MIN_SQFT, MAX_SQFT, DEPOSIT |
| RENTAL_HISTORY | Rental event changelog | RENTAL_ID, UNIT_TYPE_ID, EVENT_TYPE, OLD_VALUE, NEW_VALUE |
| RENTAL_SAVED_SEARCHES | User saved rental searches | SAVED_SEARCH_ID (PK), LOGIN_ID, SEARCH_URL, PLATFORM, RUN_COUNT |

**ODS Schema — Agent/Buyer Tables (Step 5):**

| Table | Description | Key Columns |
|---|---|---|
| AGENTS | Real estate agent profiles | AGENT_ID (PK), FULL_NAME, EMAIL, BROKERAGE, LICENSE_STATE, YEARS_EXPERIENCE, SPECIALIZATION, CITY, STATE_CODE, IS_ACTIVE, TOTAL_ACTIVE_LISTINGS, TOTAL_SOLD |
| BUYERS | Prospective/historical buyers | BUYER_ID (PK), FULL_NAME, EMAIL, PREFERRED_STATE, PREFERRED_CITY, BUDGET_MIN, BUDGET_MAX, PREFERRED_BEDROOMS, IS_PRE_APPROVED, BUYER_TYPE (First-time/Investor/Relocating/Upgrading/Downsizing) |
| BUYER_LISTING_MAP | Buyer-to-listing relationships | BUYER_ID + LISTING_ID (composite PK), AGENT_ID, NUM_INTERACTIONS, NUM_EMAILS, NUM_SHOWINGS, MADE_OFFER, OFFER_AMOUNT, DID_PURCHASE, PROPENSITY_SCORE |
| BUYER_LISTING_ACTIVITY | Individual interaction events | ACTIVITY_ID (PK, autoincrement), BUYER_ID, LISTING_ID, AGENT_ID, ACTIVITY_TYPE, ACTIVITY_DATE, EMAIL_SUBJECT, EMAIL_BODY, EMAIL_SENTIMENT_SCORE, OFFER_AMOUNT, SHOWING_FEEDBACK |

**RDW Schema:**

| Table | Description | Key Columns |
|---|---|---|
| DEAL_FACT | Closed deal transactions | DEAL_FACT_KEY (PK, autoincrement), DEAL_ID, PROPERTY_KEY, LISTING_KEY, AGENT_KEY, CLOSE_DATE, SALE_PRICE_AMOUNT, CLOSE_PRICE_AMOUNT, DEAL_COMMISSION_AMOUNT, REVENUE_AMOUNT, REDFIN_DEAL_FLAG, PROPERTY_ADDRESS_STATE_CODE |
| LISTING_DIM | Listing dimension for joins | LISTING_KEY (PK, autoincrement), LISTING_ID, PROPERTY_TYPE, PRIMARY_MARKET_NAME, CITY, STATE_CODE |

**RA Schema:**

| Table | Description | Key Columns |
|---|---|---|
| RENTAL_AGGREGATES | Pre-aggregated rental market trends | FREQUENCY, PERIOD_BEGIN, PERIOD_END, REGION_NAME, REGION_TYPE, STATE_CODE, BEDROOMS, MEDIAN_ASKING_RENT, MEDIAN_ASKING_RENT_YOY, COUNT_NEW_LISTINGS |

**Stages:**

| Stage | Purpose |
|---|---|
| `@REDFIN_DEMO.ODS.FLOOR_PLANS_STAGE` | Directory-enabled stage for floor plan text files |
| `@REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES` | Stage for blueprint PNG images |
| `@REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE` | Streamlit app files |

### Step 3: Generate Synthetic Data

Generate realistic synthetic data. Use real city/zip/address patterns for WA, OR, and CA. All data should be deterministic (seed-based) so it's reproducible.

**Target volumes:**

| Dataset | Volume | Notes |
|---|---|---|
| Listings | ~29,250 | WA ~10K, OR ~7K, CA ~12K (roughly 25% of actual market size per state). Mix of Active, Pending, Sold status. |
| Rentals | ~3,000 | Distributed across WA/OR/CA cities |
| Rental Unit Types | Multiple per rental | 1-4 unit type configs per property |
| Deals | ~5,800 | Subset of sold listings with commission and revenue |
| Listing Engagement | Multiple per listing | Daily page_views, saves, shares, contacts, showings, offers |
| Visibility Profiles | 1 per listing | Scores 0-100 for photo quality, hot home, etc. |
| Saved Searches | ~5,000 | Rental saved searches |
| Rental Aggregates | ~2,000 | Monthly aggregates by region, bedroom count |

**Key data characteristics:**
- Property types: Single Family Residential, Condo/Co-op, Townhouse, Multi-Family (2-4 Unit), Manufactured/Mobile
- Listing statuses: Active (~60%), Pending (~15%), Sold (~25%)
- Price ranges: $150K–$5M depending on state and type
- Real city names and valid lat/lon coordinates within each state
- 10% of listings should have `HAS_FLOOR_PLAN = TRUE`
- Brokerages: Redfin, Keller Williams, Windermere, John L. Scott, Coldwell Banker, Compass

### Step 4: Generate Floor Plans

For the 10% of listings flagged with `HAS_FLOOR_PLAN = TRUE`:

1. **Text descriptions**: Use `SNOWFLAKE.CORTEX.COMPLETE()` or procedural generation to create floor plan descriptions that reference the listing's actual bedroom/bathroom/sqft characteristics. Store in `FLOOR_PLAN_CONTENT` table with metadata (floor plan type: Single Story / Two Story / Split Level, num_floors, total_sq_ft, num_bedrooms, num_bathrooms).

2. **Blueprint images**: Generate architectural blueprint-style PNG images using Python (PIL/Pillow). Style: white background, black walls, room labels, dimensions, door arcs, fixtures (sinks, toilets, tubs). Store in `@REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES` stage. Update `FLOOR_PLAN_CONTENT` with IMAGE_FILE and IMAGE_PATH columns.

### Step 5: Generate Agent, Buyer, and Activity Data

1. **Agents**: Create ~4,000 agent profiles mapped to `LISTINGS.LISTING_AGENT_ID`. Distribute across the 6 brokerages and 20 cities. Generate realistic names, emails, phone numbers, specializations, and years of experience. Update `LISTINGS.LISTING_AGENT_NAME` from agent records.

2. **Buyers**: Create ~8,000 buyer profiles with preferences (state, city, budget range, bedrooms, property type), buyer type (First-time Buyer, Investor, Relocating, Upgrading, Downsizing), and pre-approval status.

3. **Buyer-Listing Map**: Map each buyer to 2-5 listings in their preferred state and budget range. For each pair, generate interaction counts. ~20% should have made an offer. ~3% of all pairs should result in a purchase (DID_PURCHASE = TRUE), concentrated on Sold listings.

4. **Activity Events**: Generate 2-12 individual events per buyer-listing pair. Activity types and approximate distribution:
   - email (~30%) — include realistic email body text with positive, negative, and neutral templates
   - click (~25%)
   - showing (~20%)
   - save (~10%)
   - inquiry (~7%)
   - open_house_visit (~5%)
   - virtual_tour (~3%)
   - offer (final event for pairs that made an offer)

   **Email templates**: Create 8+ templates each for positive ("Love this property!", "Ready to make an offer"), negative ("Passing on this one", "Too many issues"), and neutral ("Questions about the property", "Scheduling inquiry") emails. Positive emails should correlate with purchases/offers.

### Step 6: Sentiment Analysis and ML Propensity Model

1. **Sentiment scoring**: Run `SNOWFLAKE.CORTEX.SENTIMENT(EMAIL_BODY)` on all email activity records. Updates `EMAIL_SENTIMENT_SCORE` column (range: -1 to +1).

2. **ML training view**: Create a view that joins buyer-listing map with activity aggregates and buyer/listing attributes. Features (20 total):
   - Interaction counts by type (email, showing, click, save, offer, inquiry, open_house, virtual_tour)
   - Sentiment stats (avg, max, min sentiment)
   - Engagement days (span of activity)
   - Offer-to-list price ratio
   - Budget fit (1/0: listing price within buyer's budget)
   - Bedroom match (1/0: listing meets preferred bedrooms)
   - Pre-approval status
   - Made offer flag
   - Target: DID_PURCHASE (TRUE/FALSE)

3. **Train model**: Use `SNOWFLAKE.ML.CLASSIFICATION` on the training view with DID_PURCHASE as the target.

4. **Score all pairs**: Predict propensity for all 27K+ buyer-listing pairs. Update `BUYER_LISTING_MAP.PROPENSITY_SCORE` with the predicted probability. Scores >0.5 = high propensity.

### Step 7: Deploy Analytics Layer

#### 7a. Streamlit Dashboard (SiS)

Create an interactive dashboard with 3 tabs:

**For Sale tab:**
- Sidebar filters: State (multiselect), Status (multiselect), Price range (slider), Min Beds, Min Baths, Property Type, Address search, Sq Ft range, Year Built range, Features (Pool/View/Garage/Waterfront/New Construction)
- KPIs: Total results, Active/Sold counts, Median price, Median $/sqft, Avg days on market
- Pydeck ScatterplotLayer map: color-coded by status (green=Active, orange=Pending, red=Sold), hover tooltips with address/price/beds/baths/sqft/DOM
- Selectbox to pick a listing → zooms map to that address (zoom=15)
- Listing Detail panel: full property info, features, agent, description, price history
- Floor plan display: if listing has floor plan, show blueprint image via `GET_PRESIGNED_URL`
- Sortable/paginated listing cards (12 per page)
- Price by City bar chart

**Rentals tab:**
- Sidebar filters: State, Max Rent, Min Beds, Property/City search, Pet-Friendly toggle
- KPIs: Property count, Median rent, Units available
- Pydeck map (blue dots), selectbox with zoom-to-address
- Rental Detail panel: property info, amenities, pet policies, management company, unit type table
- Sortable/paginated rental cards (10 per page)

**Market Trends tab:**
- Sales summary by state/city: total listings, active, sold, median price, avg DOM
- Rental trends from RENTAL_AGGREGATES: median asking rent, YoY change, new listings by region
- Bar charts for visual summary

**SiS-specific requirements:**
- `environment.yml` at stage root with `pydeck` dependency
- Upload `streamlit_app.py` and `environment.yml` to `@REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE` root (NOT a subdirectory)
- `ROOT_LOCATION = '@REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE'`

#### 7b. Semantic Views

Create 4 semantic views using `SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML`:

**SALES_LISTINGS_VIEW** — Sales/listings analysis

- Tables: LISTINGS (ODS), DEAL_FACT (RDW), LISTING_DIM (RDW)
- Dimensions: listing_id, property_type, search_status, city, state_code, zip, full_address, listing_agent_name, listing_broker_name, has_pool, has_view, has_garage, is_new_construction, has_floor_plan, has_virtual_tour
- Time dimensions: listing_date, sale_date, off_market_date, close_date
- Facts: list_price, sale_price, original_price, price_per_sq_ft, approx_sq_ft, num_bedrooms, num_bathrooms, year_built, close_price_amount, deal_commission_amount, revenue_amount
- Metrics: total_listings, active_listings, sold_listings, median_list_price, avg_list_price, median_sale_price, avg_price_per_sqft, avg_days_on_market, total_sales_volume, total_deals, total_commission, total_revenue
- Filters: active_only, sold_only, luxury (>$2M)
- Relationships: deals_to_listing_dim (LISTING_KEY)
- Verified queries: active listings by type/market, avg price per sqft by city
- Add sample_values to key dimensions (city, state_code, zip, property_type, etc.) from actual data

**RENTALS_VIEW** — Rental market analysis

- Tables: RENTALS (ODS), RENTAL_UNIT_TYPES (ODS), RENTAL_AGGREGATES (RA)
- Dimensions: rental_id, property_name, display_city, display_state, display_postal_code, management_company, pet_policies, unit_type_name, region_name, region_type, agg_bedrooms
- Time dimensions: date_available, period_begin
- Facts: application_fee, bedrooms, full_baths, units_available, min_rent, max_rent, min_sqft, deposit, median_asking_rent, median_asking_rent_yoy, count_new_listings
- Metrics: total_rental_properties, total_units_available, median_min_rent, avg_min_rent
- Relationships: unit_types_to_rentals (RENTAL_ID)
- Verified queries: rental rates across markets, units by bedroom count and state

**LISTING_ENGAGEMENT_VIEW** — Engagement/visibility analysis

- Tables: LISTING_ENGAGEMENT (ODS), LISTINGS (ODS, aliased for join), VISIBILITY_PROFILES (ODS)
- Dimensions: engagement_id, listing_id, address, city, state, property_type, search_status
- Time dimensions: event_date
- Facts: page_views, saves, shares, contact_requests, showing_requests, offers_received, list_price, primary_photo_score, hot_home_score
- Metrics: total_page_views, total_saves, total_contact_requests, total_offers, engagement_score (weighted: views=1, saves=3, shares=2, contacts=5, showings=10, offers=20), avg_photo_score
- Relationships: engagement_to_listings (LISTING_ID)
- Verified queries: high engagement but no offers

**AGENT_ACTIVITY_VIEW** — Agent/buyer activity analysis

- Tables: AGENTS (ODS), BUYERS (ODS), BUYER_LISTING_MAP (ODS), BUYER_LISTING_ACTIVITY (ODS)
- Dimensions: agent_id, agent_name, brokerage, specialization, agent_city, agent_state, buyer_id, buyer_name, buyer_type, preferred_state, preferred_city, is_pre_approved, activity_type
- Time dimensions: activity_date, first_interaction_date, last_interaction_date
- Facts: num_interactions, num_emails, num_showings, offer_amount, propensity_score, email_sentiment_score, years_experience, budget_min, budget_max
- Metrics: agent_count, buyer_count, conversion_rate, offer_rate, avg_propensity, high_propensity_count, total_activities, total_emails, total_showings, total_offers, avg_email_sentiment
- Filters: emails_only, positive_sentiment (>0.3), negative_sentiment (<-0.3)
- Relationships: map_to_agents (AGENT_ID), map_to_buyers (BUYER_ID), activity_to_agents (AGENT_ID), activity_to_buyers (BUYER_ID)
- Verified queries: top agents by conversion, buyer propensity distribution

#### 7c. Cortex Search

Create a Cortex Search service on floor plan descriptions:

```
Service: REDFIN_DEMO.ANALYTICS.FLOOR_PLAN_SEARCH
Search column: DESCRIPTION
Attributes: LISTING_ID, FILE_NAME, FLOOR_PLAN_TYPE, NUM_FLOORS, TOTAL_SQ_FT, NUM_BEDROOMS, NUM_BATHROOMS, IMAGE_FILE, IMAGE_PATH
Source: FLOOR_PLAN_CONTENT table
Target lag: 1 day
```

### Step 8: Create Cortex Agent

Create agent `SNOWFLAKE_INTELLIGENCE.AGENTS.REDFIN_REAL_ESTATE_AGENT` in the `SNOWFLAKE_INTELLIGENCE.AGENTS` schema (create database/schema if needed, grant usage to PUBLIC).

**5 tools:**

| Tool Name | Type | Target | Use For |
|---|---|---|---|
| `sales_analyst` | cortex_analyst_text_to_sql | SALES_LISTINGS_VIEW | Property inventory, pricing, deals, commissions, agent listing counts |
| `rentals_analyst` | cortex_analyst_text_to_sql | RENTALS_VIEW | Rental properties, units, availability, rent trends |
| `engagement_analyst` | cortex_analyst_text_to_sql | LISTING_ENGAGEMENT_VIEW | Page views, saves, shares, contacts, showings, offers |
| `agent_activity_analyst` | cortex_analyst_text_to_sql | AGENT_ACTIVITY_VIEW | Agent performance, buyer behavior, sentiment, propensity |
| `floor_plan_search` | cortex_search | FLOOR_PLAN_SEARCH | Floor plan layouts, room configurations, blueprints |

**Agent instructions should include:**

- Role and scope definition (Pacific NW + CA real estate analytics)
- Tool selection decision tree (which tool for which question type)
- Multi-tool workflows (agent summary = activity + sales + engagement; market overview = sales + rentals + engagement)
- Business rules: conversion rate definition, propensity score interpretation, engagement score weighting
- Disambiguation rules: "agent listings" → sales_analyst vs "agent performance" → agent_activity_analyst
- Response formatting: tables for multi-row, precise numbers, context about sample size
- Error handling guidance

**Required grants (ACCOUNTADMIN):**

> **IMPORTANT**: The following grants require ACCOUNTADMIN. Before executing, ask the user: "Do you have ACCOUNTADMIN privileges, or can someone with ACCOUNTADMIN run these grants for you?" If not, provide the SQL block below and instruct them to have an admin run it first, then resume.

```sql
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE SYSADMIN;
CREATE DATABASE IF NOT EXISTS SNOWFLAKE_INTELLIGENCE;
GRANT USAGE ON DATABASE SNOWFLAKE_INTELLIGENCE TO ROLE PUBLIC;
CREATE SCHEMA IF NOT EXISTS SNOWFLAKE_INTELLIGENCE.AGENTS;
GRANT USAGE ON SCHEMA SNOWFLAKE_INTELLIGENCE.AGENTS TO ROLE PUBLIC;
GRANT CREATE AGENT ON SCHEMA SNOWFLAKE_INTELLIGENCE.AGENTS TO ROLE SYSADMIN;
```

---

## 5. SiS (Streamlit in Snowflake) Limitations

These were discovered through testing. All are confirmed NOT supported in SiS. The agent building the Streamlit app must avoid these patterns:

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
| `@st.cache_data` params with `_` prefix | Excluded from cache key — filters silently ignored | Remove `_` prefix from all cached function params |

### pydeck in SiS Recipe

1. Add `environment.yml` to stage root with `pydeck` dependency
2. Create minimal `pd.DataFrame` with ONLY needed columns, all cast to `float`/`int`/`str`
3. Use string expressions: `get_position='[LON, LAT]'`, `get_color='[R, G, B]'`
4. Use `radius_min_pixels`/`radius_max_pixels` for fixed-pixel dot size
5. Dynamic zoom: `ViewState(zoom=15)` when listing selected, `zoom=6` for overview

---

## 6. Business Terms

| Term | Definition |
|---|---|
| Propensity Score | ML-predicted probability (0-1) that a buyer will purchase a listing. >0.5 = high propensity |
| Conversion Rate | Purchases / total buyer-listing pairs (DID_PURCHASE = TRUE) |
| Offer Rate | Percentage of buyer-listing pairs where buyer submitted an offer |
| Engagement Score | Weighted metric: views×1 + saves×3 + shares×2 + contacts×5 + showings×10 + offers×20 |
| Email Sentiment | CORTEX.SENTIMENT score from -1 (negative) to +1 (positive) |
| Days on Market (DOM) | Days from listing date to sale/off-market date |
| Price per Sq Ft | LIST_PRICE / APPROX_SQ_FT |
| Budget Fit | Whether a listing's price falls within a buyer's stated budget range |
| Buyer Types | First-time Buyer, Investor, Relocating, Upgrading, Downsizing |
| Property Types | Single Family Residential, Condo/Co-op, Townhouse, Multi-Family (2-4 Unit), Manufactured/Mobile |
| Listing Status | Active (for sale), Pending (under contract), Sold (closed) |
| Brokerages | Redfin, Keller Williams, Windermere, John L. Scott, Coldwell Banker, Compass |

---

## 7. Sample Questions the Agent Should Answer

Use these to validate the semantic views and agent tool routing:

**Sales (→ sales_analyst):**
- How many active listings do we have by property type and market?
- What is the average price per square foot by city?
- Which zip codes have seen the largest price increases/decreases?
- Show me homes that reduced their price by more than 10%
- What's the total value of listings that closed this month vs last year?
- Which neighborhoods have the highest concentration of luxury listings (>$2M)?

**Rentals (→ rentals_analyst):**
- Compare rental rates across our top markets
- How many units are available by bedroom count and state?
- Which markets have the best rental vs buy price ratios?

**Engagement (→ engagement_analyst):**
- Show me listings with the highest engagement but no offers
- Which listings have the most page views but few showings?
- What property features correlate with fastest sales?

**Agent Activity (→ agent_activity_analyst):**
- Who are the listing agents attached to the active listings in Oregon?
- What agents have the most customer activity and what is their overall conversion rate?
- Which buyers have the highest propensity to buy?
- What is the average email sentiment by agent?

**Floor Plans (→ floor_plan_search):**
- Find 4-bedroom floor plans with a garage
- Show me two-story floor plans over 2000 sqft

**Multi-tool:**
- Give me a full picture of agent John Smith (activity + sales + engagement)
- What's the complete market overview for Seattle? (sales + rentals + engagement)

---

## 8. Optional Enhancements

Not required for the base demo, but potential additions:

- **Propensity model v2**: Tune hyperparameters, add more features, improve recall
- **Streamlit additions**: Agent performance tab, buyer funnel visualization, propensity heatmap
- **More verified queries**: Additional VQRs to improve Cortex Analyst accuracy
- **Data refresh pipeline**: Automate synthetic data regeneration for demo resets
- **Additional markets**: Expand beyond WA/OR/CA
- **Listing images**: Generate or source property photos (not just floor plans)
- **Notifications/alerts**: Alert on high-propensity buyer activity
