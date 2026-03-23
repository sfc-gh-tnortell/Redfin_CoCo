------------------------------------------------------------
-- 04_deploy_analytics.sql
-- Deploys Streamlit, Semantic Views, Cortex Search, and Agent
------------------------------------------------------------

USE ROLE SYSADMIN;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE REDFIN_DEMO;

------------------------------------------------------------
-- 1. Streamlit Dashboard
------------------------------------------------------------
CREATE STAGE IF NOT EXISTS REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE
  ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE');

-- Upload streamlit_app.py via PUT before running this:
--   PUT file://streamlit/streamlit_app.py @REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

CREATE OR REPLACE STREAMLIT REDFIN_DEMO.ANALYTICS.REDFIN_DASHBOARD
  ROOT_LOCATION = '@REDFIN_DEMO.ANALYTICS.STREAMLIT_STAGE'
  MAIN_FILE = 'streamlit_app.py'
  QUERY_WAREHOUSE = 'COMPUTE_WH'
  TITLE = 'Redfin Real Estate Dashboard'
  COMMENT = 'Interactive dashboard for WA/OR/CA listings and rentals';

------------------------------------------------------------
-- 2. Semantic Views
------------------------------------------------------------
CALL SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML(
  'REDFIN_DEMO.ANALYTICS',
  $$
name: SALES_LISTINGS_VIEW
description: "Sales listings analysis covering for-sale properties, pricing, deals, agent performance, and market trends across WA, OR, and CA."
tables:
  - name: listings
    description: "For-sale residential property listings with pricing, location, and property attributes."
    base_table:
      database: REDFIN_DEMO
      schema: ODS
      table: LISTINGS
    dimensions:
      - name: listing_id
        description: "Unique identifier for the listing"
        expr: LISTING_ID
        data_type: NUMBER
        unique: true
      - name: property_type
        synonyms: ["home type", "property category"]
        description: "Type of property"
        expr: PROPERTY_TYPE
        data_type: VARCHAR
        is_enum: true
        sample_values: ["Single Family Residential", "Condo/Co-op", "Townhouse", "Multi-Family (2-4 Unit)", "Manufactured/Mobile"]
      - name: search_status
        synonyms: ["listing status", "status"]
        description: "Current status: Active, Pending, or Sold"
        expr: SEARCH_STATUS
        data_type: VARCHAR
        is_enum: true
        sample_values: ["Active", "Pending", "Sold"]
      - name: city
        description: "City where the property is located"
        expr: CITY
        data_type: VARCHAR
      - name: state_code
        synonyms: ["state"]
        description: "Two-letter state code"
        expr: STATE_CODE
        data_type: VARCHAR
        is_enum: true
        sample_values: ["WA", "OR", "CA"]
      - name: zip
        synonyms: ["zip code", "postal code"]
        description: "5-digit ZIP code"
        expr: ZIP
        data_type: VARCHAR
      - name: full_address
        synonyms: ["address"]
        description: "Full street address"
        expr: FULL_ADDRESS
        data_type: VARCHAR
      - name: listing_agent_name
        synonyms: ["listing agent"]
        description: "Name of the listing agent"
        expr: LISTING_AGENT_NAME
        data_type: VARCHAR
      - name: selling_agent_name
        synonyms: ["buyer agent"]
        description: "Name of the selling agent"
        expr: SELLING_AGENT_NAME
        data_type: VARCHAR
      - name: listing_broker_name
        synonyms: ["brokerage"]
        description: "Name of the listing brokerage"
        expr: LISTING_BROKER_NAME
        data_type: VARCHAR
      - name: has_pool
        description: "Whether the property has a pool"
        expr: HAS_POOL
        data_type: BOOLEAN
      - name: has_view
        description: "Whether the property has a view"
        expr: HAS_VIEW
        data_type: BOOLEAN
      - name: has_garage
        description: "Whether the property has a garage"
        expr: HAS_GARAGE
        data_type: BOOLEAN
      - name: is_new_construction
        synonyms: ["new build"]
        description: "Whether this is new construction"
        expr: IS_NEW_CONSTRUCTION
        data_type: BOOLEAN
      - name: has_floor_plan
        description: "Whether listing has a floor plan"
        expr: HAS_FLOOR_PLAN
        data_type: BOOLEAN
      - name: has_virtual_tour
        synonyms: ["3D tour"]
        description: "Whether listing has a virtual tour"
        expr: HAS_VIRTUAL_TOUR
        data_type: BOOLEAN
    time_dimensions:
      - name: listing_date
        synonyms: ["listed date"]
        description: "Date when property was listed"
        expr: LISTING_DATE
        data_type: DATE
      - name: sale_date
        synonyms: ["sold date"]
        description: "Date when property was sold"
        expr: SALE_DATE
        data_type: DATE
      - name: off_market_date
        description: "Date listing went off market"
        expr: OFF_MARKET_DATE
        data_type: DATE
    facts:
      - name: list_price
        synonyms: ["asking price", "price"]
        description: "Current listing price"
        expr: LIST_PRICE
        data_type: NUMBER
      - name: sale_price
        synonyms: ["sold price"]
        description: "Final sale price"
        expr: SALE_PRICE
        data_type: NUMBER
      - name: original_price
        description: "Original listing price"
        expr: ORIGINAL_PRICE
        data_type: NUMBER
      - name: price_per_sq_ft
        synonyms: ["price per square foot"]
        description: "Price per square foot"
        expr: PRICE_PER_SQ_FT
        data_type: FLOAT
      - name: approx_sq_ft
        synonyms: ["square footage", "sqft"]
        description: "Approximate square footage"
        expr: APPROX_SQ_FT
        data_type: NUMBER
      - name: num_bedrooms
        synonyms: ["beds"]
        description: "Number of bedrooms"
        expr: NUM_BEDROOMS
        data_type: NUMBER
      - name: num_bathrooms
        synonyms: ["baths"]
        description: "Number of bathrooms"
        expr: NUM_BATHROOMS
        data_type: FLOAT
      - name: year_built
        description: "Year built"
        expr: YEAR_BUILT
        data_type: NUMBER
      - name: num_pictures
        synonyms: ["photo count"]
        description: "Number of listing photos"
        expr: NUM_PICTURES
        data_type: NUMBER
    metrics:
      - name: total_listings
        synonyms: ["listing count", "inventory"]
        description: "Total number of listings"
        expr: "COUNT(*)"
      - name: active_listings
        synonyms: ["active inventory"]
        description: "Active listings"
        expr: "COUNT_IF(SEARCH_STATUS = 'Active')"
      - name: sold_listings
        synonyms: ["homes sold"]
        description: "Sold listings"
        expr: "COUNT_IF(SEARCH_STATUS = 'Sold')"
      - name: median_list_price
        synonyms: ["median price"]
        description: "Median listing price"
        expr: "MEDIAN(LIST_PRICE)"
      - name: avg_list_price
        synonyms: ["average price"]
        description: "Average listing price"
        expr: "AVG(LIST_PRICE)"
      - name: median_sale_price
        description: "Median sale price"
        expr: "MEDIAN(SALE_PRICE)"
      - name: avg_price_per_sqft
        description: "Average price per sqft"
        expr: "AVG(PRICE_PER_SQ_FT)"
      - name: avg_days_on_market
        synonyms: ["average DOM"]
        description: "Average days on market"
        expr: "AVG(DATEDIFF('day', LISTING_DATE, COALESCE(SALE_DATE, OFF_MARKET_DATE, CURRENT_DATE())))"
      - name: total_sales_volume
        description: "Sum of all sale prices"
        expr: "SUM(SALE_PRICE)"
    filters:
      - name: active_only
        description: "Only active listings"
        expr: "SEARCH_STATUS = 'Active'"
      - name: sold_only
        description: "Only sold listings"
        expr: "SEARCH_STATUS = 'Sold'"
      - name: luxury
        description: "Listings over 2M"
        expr: "LIST_PRICE >= 2000000"
  - name: deals
    description: "Deal/transaction records."
    base_table:
      database: REDFIN_DEMO
      schema: RDW
      table: DEAL_FACT
    dimensions:
      - name: deal_id
        description: "Unique deal ID"
        expr: DEAL_ID
        data_type: NUMBER
        unique: true
      - name: redfin_deal_flag
        description: "Redfin deal flag"
        expr: REDFIN_DEAL_FLAG
        data_type: VARCHAR
        is_enum: true
        sample_values: ["Y", "N"]
      - name: deal_state_code
        synonyms: ["deal state"]
        description: "Deal state"
        expr: PROPERTY_ADDRESS_STATE_CODE
        data_type: VARCHAR
    time_dimensions:
      - name: close_date
        description: "Close date"
        expr: CLOSE_DATE
        data_type: TIMESTAMP_NTZ
    facts:
      - name: close_price_amount
        description: "Close price"
        expr: CLOSE_PRICE_AMOUNT
        data_type: NUMBER
      - name: deal_commission_amount
        synonyms: ["commission"]
        description: "Commission"
        expr: DEAL_COMMISSION_AMOUNT
        data_type: NUMBER
      - name: revenue_amount
        synonyms: ["revenue"]
        description: "Revenue"
        expr: REVENUE_AMOUNT
        data_type: NUMBER
    metrics:
      - name: total_deals
        description: "Total deals"
        expr: "COUNT(*)"
      - name: total_commission
        description: "Total commission"
        expr: "SUM(DEAL_COMMISSION_AMOUNT)"
      - name: total_revenue
        description: "Total revenue"
        expr: "SUM(REVENUE_AMOUNT)"
  - name: listing_dim
    description: "Listing dimension with market attributes."
    base_table:
      database: REDFIN_DEMO
      schema: RDW
      table: LISTING_DIM
    dimensions:
      - name: listing_key
        description: "Surrogate key"
        expr: LISTING_KEY
        data_type: NUMBER
        unique: true
      - name: primary_market_name
        synonyms: ["market"]
        description: "Primary market area"
        expr: PRIMARY_MARKET_NAME
        data_type: VARCHAR
      - name: dim_city
        description: "City"
        expr: CITY
        data_type: VARCHAR
      - name: dim_state_code
        description: "State"
        expr: STATE_CODE
        data_type: VARCHAR
relationships:
  - name: deals_to_listing_dim
    left_table: deals
    right_table: listing_dim
    relationship_columns:
      - left_column: LISTING_KEY
        right_column: LISTING_KEY
verified_queries:
  - name: active_listings_by_type
    question: "How many active listings do we have by property type and market?"
    use_as_onboarding_question: true
    sql: |
      SELECT PROPERTY_TYPE, STATE_CODE, CITY, COUNT(*) AS ACTIVE_LISTINGS
      FROM REDFIN_DEMO.ODS.LISTINGS WHERE SEARCH_STATUS = 'Active'
      GROUP BY PROPERTY_TYPE, STATE_CODE, CITY ORDER BY ACTIVE_LISTINGS DESC
  - name: avg_price_sqft
    question: "What is the average price per square foot by city?"
    use_as_onboarding_question: true
    sql: |
      SELECT CITY, STATE_CODE, ROUND(AVG(PRICE_PER_SQ_FT), 2) AS AVG_PRICE_PER_SQFT, COUNT(*) AS NUM_LISTINGS
      FROM REDFIN_DEMO.ODS.LISTINGS WHERE PRICE_PER_SQ_FT IS NOT NULL
      GROUP BY CITY, STATE_CODE ORDER BY AVG_PRICE_PER_SQFT DESC
$$
);

CALL SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML(
  'REDFIN_DEMO.ANALYTICS',
  $$
name: RENTALS_VIEW
description: "Rental market analysis covering properties, unit types, availability, and aggregates."
tables:
  - name: rentals
    description: "Rental properties."
    base_table:
      database: REDFIN_DEMO
      schema: ODS
      table: RENTALS
    dimensions:
      - name: rental_id
        description: "Rental property ID"
        expr: RENTAL_ID
        data_type: VARCHAR
        unique: true
      - name: property_name
        synonyms: ["building name"]
        description: "Property name"
        expr: PROPERTY_NAME
        data_type: VARCHAR
      - name: display_city
        synonyms: ["city"]
        description: "City"
        expr: DISPLAY_CITY
        data_type: VARCHAR
      - name: display_state
        synonyms: ["state"]
        description: "State"
        expr: DISPLAY_STATE_OR_PROVINCE
        data_type: VARCHAR
        is_enum: true
        sample_values: ["WA", "OR", "CA"]
      - name: display_postal_code
        synonyms: ["zip"]
        description: "Zip"
        expr: DISPLAY_POSTAL_CODE
        data_type: VARCHAR
      - name: management_company
        description: "Management company"
        expr: MANAGEMENT_COMPANY
        data_type: VARCHAR
      - name: pet_policies
        synonyms: ["pet friendly"]
        description: "Pet policies"
        expr: PET_POLICIES
        data_type: VARCHAR
    time_dimensions:
      - name: date_available
        description: "Date available"
        expr: DATE_AVAILABLE
        data_type: DATE
    facts:
      - name: application_fee
        description: "Application fee"
        expr: APPLICATION_FEE
        data_type: NUMBER
    metrics:
      - name: total_rental_properties
        description: "Total properties"
        expr: "COUNT(*)"
  - name: rental_unit_types
    description: "Unit type configurations."
    base_table:
      database: REDFIN_DEMO
      schema: ODS
      table: RENTAL_UNIT_TYPES
    dimensions:
      - name: unit_type_id
        description: "Unit type ID"
        expr: UNIT_TYPE_ID
        data_type: VARCHAR
      - name: unit_type_name
        synonyms: ["unit type"]
        description: "Unit type name"
        expr: UNIT_TYPE_NAME
        data_type: VARCHAR
      - name: rut_rental_id
        description: "Rental ID"
        expr: RENTAL_ID
        data_type: VARCHAR
    facts:
      - name: bedrooms
        synonyms: ["beds"]
        description: "Bedrooms"
        expr: BEDROOMS
        data_type: NUMBER
      - name: full_baths
        synonyms: ["baths"]
        description: "Bathrooms"
        expr: FULL_BATHS
        data_type: NUMBER
      - name: units_available
        description: "Units available"
        expr: UNITS_AVAILABLE
        data_type: NUMBER
      - name: min_rent
        synonyms: ["starting rent"]
        description: "Min rent"
        expr: MIN_RENT
        data_type: NUMBER
      - name: max_rent
        description: "Max rent"
        expr: MAX_RENT
        data_type: NUMBER
      - name: min_sqft
        description: "Min sqft"
        expr: MIN_SQFT
        data_type: NUMBER
      - name: deposit
        synonyms: ["security deposit"]
        description: "Deposit"
        expr: DEPOSIT
        data_type: NUMBER
    metrics:
      - name: total_units_available
        description: "Total units"
        expr: "SUM(UNITS_AVAILABLE)"
      - name: median_min_rent
        synonyms: ["median rent"]
        description: "Median rent"
        expr: "MEDIAN(MIN_RENT)"
      - name: avg_min_rent
        synonyms: ["average rent"]
        description: "Average rent"
        expr: "AVG(MIN_RENT)"
  - name: rental_aggregates
    description: "Rental market trends."
    base_table:
      database: REDFIN_DEMO
      schema: RA
      table: RENTAL_AGGREGATES
    dimensions:
      - name: region_name
        synonyms: ["city"]
        description: "Region"
        expr: REGION_NAME
        data_type: VARCHAR
      - name: region_type
        description: "Region type"
        expr: REGION_TYPE
        data_type: VARCHAR
        is_enum: true
        sample_values: ["city", "state"]
      - name: agg_state_code
        synonyms: ["state"]
        description: "State"
        expr: STATE_CODE
        data_type: VARCHAR
        is_enum: true
        sample_values: ["WA", "OR", "CA"]
      - name: agg_bedrooms
        synonyms: ["bedrooms"]
        description: "Bedrooms"
        expr: BEDROOMS
        data_type: VARCHAR
    time_dimensions:
      - name: period_begin
        synonyms: ["start date"]
        description: "Period start"
        expr: PERIOD_BEGIN
        data_type: DATE
    facts:
      - name: median_asking_rent
        synonyms: ["median rent"]
        description: "Median asking rent"
        expr: MEDIAN_ASKING_RENT
        data_type: FLOAT
      - name: median_asking_rent_yoy
        description: "YoY rent change"
        expr: MEDIAN_ASKING_RENT_YOY
        data_type: FLOAT
      - name: count_new_listings
        description: "New listings"
        expr: COUNT_NEW_LISTINGS
        data_type: NUMBER
relationships:
  - name: unit_types_to_rentals
    left_table: rental_unit_types
    right_table: rentals
    relationship_columns:
      - left_column: RENTAL_ID
        right_column: RENTAL_ID
verified_queries:
  - name: rental_markets
    question: "Compare rental rates across markets"
    use_as_onboarding_question: true
    sql: |
      SELECT r.DISPLAY_CITY AS CITY, r.DISPLAY_STATE_OR_PROVINCE AS STATE,
             COUNT(DISTINCT r.RENTAL_ID) AS NUM_PROPERTIES,
             ROUND(AVG(rut.MIN_RENT), 0) AS AVG_MIN_RENT,
             SUM(rut.UNITS_AVAILABLE) AS TOTAL_AVAILABLE
      FROM REDFIN_DEMO.ODS.RENTALS r
      JOIN REDFIN_DEMO.ODS.RENTAL_UNIT_TYPES rut ON r.RENTAL_ID = rut.RENTAL_ID
      GROUP BY r.DISPLAY_CITY, r.DISPLAY_STATE_OR_PROVINCE ORDER BY AVG_MIN_RENT DESC
  - name: units_by_bedroom
    question: "How many units are available by bedroom count and state?"
    use_as_onboarding_question: true
    sql: |
      SELECT r.DISPLAY_STATE_OR_PROVINCE AS STATE, rut.BEDROOMS,
             SUM(rut.UNITS_AVAILABLE) AS TOTAL_AVAILABLE, ROUND(AVG(rut.MIN_RENT), 0) AS AVG_RENT
      FROM REDFIN_DEMO.ODS.RENTALS r
      JOIN REDFIN_DEMO.ODS.RENTAL_UNIT_TYPES rut ON r.RENTAL_ID = rut.RENTAL_ID
      GROUP BY r.DISPLAY_STATE_OR_PROVINCE, rut.BEDROOMS ORDER BY STATE, BEDROOMS
$$
);

CALL SYSTEM$CREATE_SEMANTIC_VIEW_FROM_YAML(
  'REDFIN_DEMO.ANALYTICS',
  $$
name: LISTING_ENGAGEMENT_VIEW
description: "Listing engagement and visibility analysis."
tables:
  - name: listing_engagement
    description: "Daily engagement metrics per listing."
    base_table:
      database: REDFIN_DEMO
      schema: ODS
      table: LISTING_ENGAGEMENT
    dimensions:
      - name: engagement_id
        description: "Engagement record ID"
        expr: ENGAGEMENT_ID
        data_type: NUMBER
        unique: true
      - name: eng_listing_id
        description: "Listing ID"
        expr: LISTING_ID
        data_type: NUMBER
    time_dimensions:
      - name: event_date
        synonyms: ["engagement date"]
        description: "Engagement date"
        expr: EVENT_DATE
        data_type: DATE
    facts:
      - name: page_views
        synonyms: ["views"]
        description: "Page views"
        expr: PAGE_VIEWS
        data_type: NUMBER
      - name: saves
        synonyms: ["favorites"]
        description: "Saves"
        expr: SAVES
        data_type: NUMBER
      - name: shares
        description: "Shares"
        expr: SHARES
        data_type: NUMBER
      - name: contact_requests
        synonyms: ["leads"]
        description: "Contacts"
        expr: CONTACT_REQUESTS
        data_type: NUMBER
      - name: showing_requests
        synonyms: ["showings"]
        description: "Showings"
        expr: SHOWING_REQUESTS
        data_type: NUMBER
      - name: offers_received
        synonyms: ["offers"]
        description: "Offers"
        expr: OFFERS_RECEIVED
        data_type: NUMBER
    metrics:
      - name: total_page_views
        description: "Total views"
        expr: "SUM(PAGE_VIEWS)"
      - name: total_saves
        description: "Total saves"
        expr: "SUM(SAVES)"
      - name: total_contact_requests
        description: "Total contacts"
        expr: "SUM(CONTACT_REQUESTS)"
      - name: total_offers
        description: "Total offers"
        expr: "SUM(OFFERS_RECEIVED)"
      - name: engagement_score
        description: "Weighted engagement"
        expr: "SUM(PAGE_VIEWS + SAVES*3 + SHARES*2 + CONTACT_REQUESTS*5 + SHOWING_REQUESTS*10 + OFFERS_RECEIVED*20)"
  - name: listings_for_engagement
    description: "Listing details for engagement joins."
    base_table:
      database: REDFIN_DEMO
      schema: ODS
      table: LISTINGS
    primary_key:
      columns:
        - LISTING_ID
    dimensions:
      - name: le_listing_id
        description: "Listing ID"
        expr: LISTING_ID
        data_type: NUMBER
        unique: true
      - name: le_full_address
        synonyms: ["address"]
        description: "Address"
        expr: FULL_ADDRESS
        data_type: VARCHAR
      - name: le_city
        synonyms: ["city"]
        description: "City"
        expr: CITY
        data_type: VARCHAR
      - name: le_state_code
        synonyms: ["state"]
        description: "State"
        expr: STATE_CODE
        data_type: VARCHAR
        is_enum: true
        sample_values: ["WA", "OR", "CA"]
      - name: le_property_type
        synonyms: ["property type"]
        description: "Property type"
        expr: PROPERTY_TYPE
        data_type: VARCHAR
      - name: le_search_status
        synonyms: ["status"]
        description: "Status"
        expr: SEARCH_STATUS
        data_type: VARCHAR
        is_enum: true
        sample_values: ["Active", "Pending", "Sold"]
    facts:
      - name: le_list_price
        synonyms: ["price"]
        description: "Price"
        expr: LIST_PRICE
        data_type: NUMBER
  - name: visibility_profiles
    description: "Visibility scores."
    base_table:
      database: REDFIN_DEMO
      schema: ODS
      table: VISIBILITY_PROFILES
    primary_key:
      columns:
        - VISIBILITY_PROFILE_ID
    dimensions:
      - name: visibility_profile_id
        description: "Profile ID"
        expr: VISIBILITY_PROFILE_ID
        data_type: NUMBER
        unique: true
    facts:
      - name: primary_photo_score
        description: "Photo quality (0-100)"
        expr: PRIMARY_PHOTO
        data_type: NUMBER
      - name: hot_home_score
        synonyms: ["hot home"]
        description: "Hot home score (0-100)"
        expr: HOT_HOME
        data_type: NUMBER
    metrics:
      - name: avg_photo_score
        description: "Avg photo quality"
        expr: "AVG(ALL_PHOTOS)"
relationships:
  - name: engagement_to_listings
    left_table: listing_engagement
    right_table: listings_for_engagement
    relationship_columns:
      - left_column: LISTING_ID
        right_column: LISTING_ID
verified_queries:
  - name: high_engagement_no_offers
    question: "Show me listings with the highest engagement but no offers"
    use_as_onboarding_question: true
    sql: |
      SELECT l.LISTING_ID, l.FULL_ADDRESS, l.CITY, l.STATE_CODE, l.LIST_PRICE,
             SUM(e.PAGE_VIEWS) AS TOTAL_VIEWS, SUM(e.SAVES) AS TOTAL_SAVES
      FROM REDFIN_DEMO.ODS.LISTING_ENGAGEMENT e
      JOIN REDFIN_DEMO.ODS.LISTINGS l ON e.LISTING_ID = l.LISTING_ID
      GROUP BY l.LISTING_ID, l.FULL_ADDRESS, l.CITY, l.STATE_CODE, l.LIST_PRICE
      HAVING SUM(e.OFFERS_RECEIVED) = 0 ORDER BY TOTAL_VIEWS DESC LIMIT 20
$$
);

------------------------------------------------------------
-- 3. Cortex Search on Floor Plans
------------------------------------------------------------
USE ROLE ACCOUNTADMIN;
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE SYSADMIN;
USE ROLE SYSADMIN;

CREATE OR REPLACE CORTEX SEARCH SERVICE REDFIN_DEMO.ANALYTICS.FLOOR_PLAN_SEARCH
  ON DESCRIPTION
  ATTRIBUTES LISTING_ID, FILE_NAME, FLOOR_PLAN_TYPE, NUM_FLOORS, TOTAL_SQ_FT, NUM_BEDROOMS, NUM_BATHROOMS, IMAGE_FILE, IMAGE_PATH
  WAREHOUSE = COMPUTE_WH
  TARGET_LAG = '1 day'
AS (
  SELECT
    CAST(CONTENT_ID AS VARCHAR) AS CONTENT_ID,
    LISTING_ID, FILE_NAME, FLOOR_PLAN_TYPE, NUM_FLOORS,
    TOTAL_SQ_FT, NUM_BEDROOMS, NUM_BATHROOMS, DESCRIPTION,
    IMAGE_FILE, IMAGE_PATH
  FROM REDFIN_DEMO.ODS.FLOOR_PLAN_CONTENT
);

------------------------------------------------------------
-- 4. Cortex Agent for Snowflake Intelligence
------------------------------------------------------------
CREATE DATABASE IF NOT EXISTS SNOWFLAKE_INTELLIGENCE;
GRANT USAGE ON DATABASE SNOWFLAKE_INTELLIGENCE TO ROLE PUBLIC;
CREATE SCHEMA IF NOT EXISTS SNOWFLAKE_INTELLIGENCE.AGENTS;
GRANT USAGE ON SCHEMA SNOWFLAKE_INTELLIGENCE.AGENTS TO ROLE PUBLIC;
GRANT CREATE AGENT ON SCHEMA SNOWFLAKE_INTELLIGENCE.AGENTS TO ROLE SYSADMIN;

CREATE OR REPLACE AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.REDFIN_REAL_ESTATE_AGENT
  COMMENT = 'Redfin real estate agent combining sales, rentals, engagement analytics, and floor plan search.'
  PROFILE = '{"display_name": "Redfin Real Estate Agent"}'
  FROM SPECIFICATION $$
  {
    "models": {"orchestration": "claude-4-sonnet"},
    "instructions": {
      "orchestration": "You are a real estate analytics assistant for Redfin covering WA, OR, and CA markets. Use sales_analyst for for-sale listings/pricing/agents/deals. Use rentals_analyst for rental properties/units/availability. Use engagement_analyst for listing engagement metrics. Use floor_plan_search for floor plan details, room layouts, and floor plan images. When floor plan search results include IMAGE_FILE or IMAGE_PATH, mention that a floor plan image is available and provide the image file name so users can reference it. Floor plan images are stored at @REDFIN_DEMO.ODS.FLOOR_PLAN_IMAGES/ and can be accessed via GET_PRESIGNED_URL.",
      "response": "Provide clear, data-driven answers. Prefer tables. Be concise. When floor plans include images, mention the image filename."
    },
    "tools": [
      {"tool_spec": {"type": "cortex_analyst_text_to_sql", "name": "sales_analyst", "description": "Query for-sale listings, pricing, agents, deals, and sales trends."}},
      {"tool_spec": {"type": "cortex_analyst_text_to_sql", "name": "rentals_analyst", "description": "Query rental properties, unit types, availability, and rental trends."}},
      {"tool_spec": {"type": "cortex_analyst_text_to_sql", "name": "engagement_analyst", "description": "Query listing engagement: views, saves, shares, contacts, showings, offers."}},
      {"tool_spec": {"type": "cortex_search", "name": "floor_plan_search", "description": "Search floor plan documents for property layouts, features, and floor plan images. Results include IMAGE_FILE and IMAGE_PATH attributes for blueprint images."}}
    ],
    "tool_resources": {
      "sales_analyst": {"semantic_view": "REDFIN_DEMO.ANALYTICS.SALES_LISTINGS_VIEW", "execution_environment": {"type": "warehouse", "warehouse": "COMPUTE_WH"}},
      "rentals_analyst": {"semantic_view": "REDFIN_DEMO.ANALYTICS.RENTALS_VIEW", "execution_environment": {"type": "warehouse", "warehouse": "COMPUTE_WH"}},
      "engagement_analyst": {"semantic_view": "REDFIN_DEMO.ANALYTICS.LISTING_ENGAGEMENT_VIEW", "execution_environment": {"type": "warehouse", "warehouse": "COMPUTE_WH"}},
      "floor_plan_search": {"search_service": "REDFIN_DEMO.ANALYTICS.FLOOR_PLAN_SEARCH", "max_results": 10}
    }
  }
  $$;

GRANT USAGE ON AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.REDFIN_REAL_ESTATE_AGENT TO ROLE PUBLIC;
