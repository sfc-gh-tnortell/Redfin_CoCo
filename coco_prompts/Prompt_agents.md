SUMMARY
You will create sales agents to map to the active listings and generate history (sales, showings, emails etc.) to be able to conduct agent activity analysis.  This is only for sale listings not for rentals.

For all steps write them into a file structure including DDL, data generated etc. so that I could reproduce this on my own in a different account. 

REQUIREMENTS
1. Create an agent table and map them to the active listings. 
2. Generate a prospective or historical buyer table. 
3. Crate a dataset for past sold listings (this can smaller than the active, roughly 20% of total) that maps to the newly created agents.
4. Generate emails, clicks, showings etc. for agents and the houses they are mapped to for both active and past listings.
5. Have a mapping table of buyers and listings they are communicating with or had communicated (offers, emails, showings etc.).  MAke sure there is more than one person interested in a listing.
6. Do sentiment analysis on the emails and analyze activity from step 4 on the buyer dataset and create a propensity to buy ML model
7. For the mapping table in step 5 add a field for propensity to buy on the listing that is derived from the ML model in step 6.
8. Create a cortex analyst or search object and add it back into the REDFIN_REAL_ESTATE_AGENT created in prompt.md


Sample Questions For semantic view creation: 
1. Who are the listing agents attached to the active listings in Oregon?
2. What agents have the most customer activity and what is their overall conversion rate for sales?

---

## IMPLEMENTATION DETAILS

### New Tables Created (REDFIN_DEMO.ODS)

| Table | Rows | Description |
|---|---|---|
| AGENTS | 4,001 | Agent profiles (IDs 1000-5000) mapped to LISTINGS.LISTING_AGENT_ID |
| BUYERS | 8,000 | Prospective/historical buyers with preferences, budget, buyer type |
| BUYER_LISTING_MAP | 27,926 | Buyer-to-listing mapping with interaction counts, offers, DID_PURCHASE, PROPENSITY_SCORE |
| BUYER_LISTING_ACTIVITY | 209,289 | Individual events: 61k emails, 51k clicks, 41k showings, 20k saves, 14k inquiries, 10k open house visits, 6k virtual tours, 5.5k offers |
| PROPENSITY_TRAINING_V (view) | 27,926 | ML feature engineering view joining activity aggregates with buyer/listing attributes |

### New Analytics Objects (REDFIN_DEMO.ANALYTICS)

| Object | Type | Description |
|---|---|---|
| PROPENSITY_MODEL | ML.CLASSIFICATION | Snowflake ML classification model trained on buyer activity features to predict purchase probability |
| AGENT_ACTIVITY_VIEW | Semantic View | Cortex Analyst semantic view for agent/buyer/activity analysis with 4 tables, 4 relationships, 4 verified queries |

### Data Pipeline (scripts/05_agent_buyer_setup.sql)

1. **DDL** - Creates AGENTS, BUYERS, BUYER_LISTING_MAP, BUYER_LISTING_ACTIVITY tables
2. **Agent Generation** - 4,001 agents with names, brokerages, specializations, cities; updates LISTINGS.LISTING_AGENT_NAME
3. **Buyer Generation** - 8,000 buyers with budget ranges, preferred states/cities, buyer types (First-time, Investor, Relocating, Upgrading, Downsizing)
4. **Buyer-Listing Mapping** - Each buyer mapped to 2-5 listings in preferred state/budget; ~236 purchases, ~5,540 offers
5. **Activity Events** - 2-12 events per buyer-listing pair with realistic email templates (positive/negative/neutral)
6. **Sentiment Analysis** - `SNOWFLAKE.CORTEX.SENTIMENT()` on 61,100 email bodies; distribution: 26k positive, 24k neutral, 11k negative
7. **ML Training View** - 20 features: interaction counts by type, sentiment stats, offer-to-list ratio, budget fit, bedroom match, pre-approval
8. **ML Model Training** - `SNOWFLAKE.ML.CLASSIFICATION` model; eval: 100% precision on TRUE class, 61.5% recall
9. **Propensity Scoring** - All 27,926 buyer-listing pairs scored; 160 high-propensity (>0.5) out of 236 actual purchases

### Agent Updated

The `SNOWFLAKE_INTELLIGENCE.AGENTS.REDFIN_REAL_ESTATE_AGENT` now has 5 tools:
1. `sales_analyst` → SALES_LISTINGS_VIEW
2. `rentals_analyst` → RENTALS_VIEW
3. `engagement_analyst` → LISTING_ENGAGEMENT_VIEW
4. **`agent_activity_analyst`** → AGENT_ACTIVITY_VIEW (NEW)
5. `floor_plan_search` → FLOOR_PLAN_SEARCH

### Files

| File | Purpose |
|---|---|
| `scripts/05_agent_buyer_setup.sql` | Full reproducible script: DDL, data gen, sentiment, ML model, scoring |
| `scripts/05a_agent_activity_semantic_view.yaml` | Agent Activity semantic view YAML (source of truth) |
