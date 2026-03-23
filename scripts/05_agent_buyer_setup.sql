------------------------------------------------------------
-- 05_agent_buyer_setup.sql
-- Creates agent, buyer, and activity data for agent performance analysis
-- Includes sentiment analysis and ML propensity-to-buy model
------------------------------------------------------------

USE ROLE SYSADMIN;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE REDFIN_DEMO;

------------------------------------------------------------
-- 1. DDL: Create Tables
------------------------------------------------------------

CREATE OR REPLACE TABLE REDFIN_DEMO.ODS.AGENTS (
    AGENT_ID NUMBER PRIMARY KEY,
    FIRST_NAME VARCHAR,
    LAST_NAME VARCHAR,
    FULL_NAME VARCHAR,
    EMAIL VARCHAR,
    PHONE VARCHAR,
    BROKERAGE VARCHAR,
    LICENSE_NUMBER VARCHAR,
    LICENSE_STATE VARCHAR,
    YEARS_EXPERIENCE NUMBER,
    SPECIALIZATION VARCHAR,
    CITY VARCHAR,
    STATE_CODE VARCHAR,
    BIO VARCHAR,
    JOIN_DATE DATE,
    IS_ACTIVE BOOLEAN,
    TOTAL_ACTIVE_LISTINGS NUMBER DEFAULT 0,
    TOTAL_SOLD NUMBER DEFAULT 0,
    CREATION_DATE TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

CREATE OR REPLACE TABLE REDFIN_DEMO.ODS.BUYERS (
    BUYER_ID NUMBER PRIMARY KEY,
    FIRST_NAME VARCHAR,
    LAST_NAME VARCHAR,
    FULL_NAME VARCHAR,
    EMAIL VARCHAR,
    PHONE VARCHAR,
    PREFERRED_STATE VARCHAR,
    PREFERRED_CITY VARCHAR,
    BUDGET_MIN NUMBER,
    BUDGET_MAX NUMBER,
    PREFERRED_BEDROOMS NUMBER,
    PREFERRED_PROPERTY_TYPE VARCHAR,
    IS_PRE_APPROVED BOOLEAN,
    BUYER_TYPE VARCHAR,
    REGISTRATION_DATE DATE,
    CREATION_DATE TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

CREATE OR REPLACE TABLE REDFIN_DEMO.ODS.BUYER_LISTING_MAP (
    BUYER_ID NUMBER,
    LISTING_ID NUMBER,
    AGENT_ID NUMBER,
    FIRST_INTERACTION_DATE DATE,
    LAST_INTERACTION_DATE DATE,
    NUM_INTERACTIONS NUMBER DEFAULT 0,
    NUM_EMAILS NUMBER DEFAULT 0,
    NUM_SHOWINGS NUMBER DEFAULT 0,
    MADE_OFFER BOOLEAN DEFAULT FALSE,
    OFFER_AMOUNT NUMBER,
    DID_PURCHASE BOOLEAN DEFAULT FALSE,
    PROPENSITY_SCORE FLOAT,
    PRIMARY KEY (BUYER_ID, LISTING_ID)
);

CREATE OR REPLACE TABLE REDFIN_DEMO.ODS.BUYER_LISTING_ACTIVITY (
    ACTIVITY_ID NUMBER AUTOINCREMENT,
    BUYER_ID NUMBER,
    LISTING_ID NUMBER,
    AGENT_ID NUMBER,
    ACTIVITY_TYPE VARCHAR,
    ACTIVITY_DATE DATE,
    EMAIL_SUBJECT VARCHAR,
    EMAIL_BODY VARCHAR(4000),
    EMAIL_SENTIMENT_SCORE FLOAT,
    OFFER_AMOUNT NUMBER,
    SHOWING_FEEDBACK VARCHAR(2000),
    NOTES VARCHAR(1000),
    CREATION_DATE TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

------------------------------------------------------------
-- 2. Generate AGENTS (4,001 agents mapped to LISTING_AGENT_ID 1000-5000)
------------------------------------------------------------

INSERT INTO REDFIN_DEMO.ODS.AGENTS (AGENT_ID, FIRST_NAME, LAST_NAME, FULL_NAME, EMAIL, PHONE, BROKERAGE, LICENSE_NUMBER, LICENSE_STATE, YEARS_EXPERIENCE, SPECIALIZATION, CITY, STATE_CODE, BIO, JOIN_DATE, IS_ACTIVE)
WITH first_names AS (
    SELECT COLUMN1 AS FNAME, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('James'),('Mary'),('Robert'),('Patricia'),('John'),('Jennifer'),('Michael'),('Linda'),('David'),('Elizabeth'),
        ('William'),('Barbara'),('Richard'),('Susan'),('Joseph'),('Jessica'),('Thomas'),('Sarah'),('Christopher'),('Karen'),
        ('Charles'),('Lisa'),('Daniel'),('Nancy'),('Matthew'),('Betty'),('Anthony'),('Margaret'),('Mark'),('Sandra'),
        ('Donald'),('Ashley'),('Steven'),('Dorothy'),('Andrew'),('Kimberly'),('Paul'),('Emily'),('Joshua'),('Donna'),
        ('Kenneth'),('Michelle'),('Kevin'),('Carol'),('Brian'),('Amanda'),('George'),('Melissa'),('Timothy'),('Deborah'),
        ('Ronald'),('Stephanie'),('Edward'),('Rebecca'),('Jason'),('Sharon'),('Jeffrey'),('Laura'),('Ryan'),('Cynthia'),
        ('Jacob'),('Kathleen'),('Gary'),('Amy'),('Nicholas'),('Angela'),('Eric'),('Shirley'),('Jonathan'),('Anna'),
        ('Stephen'),('Brenda'),('Larry'),('Pamela'),('Justin'),('Emma'),('Scott'),('Nicole'),('Brandon'),('Helen')
    )
),
last_names AS (
    SELECT COLUMN1 AS LNAME, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Smith'),('Johnson'),('Williams'),('Brown'),('Jones'),('Garcia'),('Miller'),('Davis'),('Rodriguez'),('Martinez'),
        ('Hernandez'),('Lopez'),('Gonzalez'),('Wilson'),('Anderson'),('Thomas'),('Taylor'),('Moore'),('Jackson'),('Martin'),
        ('Lee'),('Perez'),('Thompson'),('White'),('Harris'),('Sanchez'),('Clark'),('Ramirez'),('Lewis'),('Robinson'),
        ('Walker'),('Young'),('Allen'),('King'),('Wright'),('Scott'),('Torres'),('Nguyen'),('Hill'),('Flores'),
        ('Green'),('Adams'),('Nelson'),('Baker'),('Hall'),('Rivera'),('Campbell'),('Mitchell'),('Carter'),('Roberts'),
        ('Chen'),('Phillips'),('Evans'),('Turner'),('Patel'),('Collins'),('Stewart'),('Murphy'),('Reed'),('Cook'),
        ('Morgan'),('Bell'),('Bailey'),('Cooper'),('Richardson'),('Cox'),('Howard'),('Ward'),('Peterson'),('Gray'),
        ('Kim'),('Watson'),('Brooks'),('Kelly'),('Sanders'),('Price'),('Bennett'),('Wood'),('Barnes'),('Ross')
    )
),
brokerages AS (
    SELECT COLUMN1 AS BROKERAGE_NAME, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Redfin'),('Keller Williams'),('Windermere'),('John L. Scott'),('Coldwell Banker'),('Compass')
    )
),
specializations AS (
    SELECT COLUMN1 AS SPEC, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Residential'),('Luxury'),('First-time Buyers'),('Investment Properties'),('Condos'),('Waterfront'),('New Construction'),('Relocation')
    )
),
cities AS (
    SELECT COLUMN1 AS CITY_NAME, COLUMN2 AS ST, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Seattle','WA'),('Portland','OR'),('Los Angeles','CA'),('San Francisco','CA'),('San Diego','CA'),
        ('Sacramento','CA'),('Tacoma','WA'),('Vancouver','WA'),('Eugene','OR'),('San Jose','CA'),
        ('Irvine','CA'),('Oakland','CA'),('Bellevue','WA'),('Olympia','WA'),('Salem','OR'),
        ('Bend','OR'),('Redmond','WA'),('Fresno','CA'),('Long Beach','CA'),('Anaheim','CA')
    )
),
agent_ids AS (
    SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) + 999 AS AID
    FROM TABLE(GENERATOR(ROWCOUNT => 4001))
)
SELECT
    a.AID,
    f.FNAME,
    l.LNAME,
    f.FNAME || ' ' || l.LNAME,
    LOWER(f.FNAME || '.' || l.LNAME || a.AID || '@' ||
        CASE MOD(a.AID, 6) WHEN 0 THEN 'redfin.com' WHEN 1 THEN 'kwrealty.com' WHEN 2 THEN 'windermere.com'
            WHEN 3 THEN 'johnlscott.com' WHEN 4 THEN 'coldwellbanker.com' ELSE 'compass.com' END),
    '(' || (200 + MOD(a.AID, 800))::VARCHAR || ') ' ||
        LPAD((100 + MOD(a.AID * 7, 900))::VARCHAR, 3, '0') || '-' ||
        LPAD((1000 + MOD(a.AID * 13, 9000))::VARCHAR, 4, '0'),
    b.BROKERAGE_NAME,
    'RE-' || LPAD(a.AID::VARCHAR, 6, '0'),
    c.ST,
    1 + MOD(ABS(HASH(a.AID)), 30),
    s.SPEC,
    c.CITY_NAME,
    c.ST,
    s.SPEC || ' specialist in ' || c.CITY_NAME || ', ' || c.ST || ' with ' || (1 + MOD(ABS(HASH(a.AID)), 30))::VARCHAR || ' years of experience.',
    DATEADD('day', -1 * (365 + MOD(ABS(HASH(a.AID * 3)), 3650)), CURRENT_DATE()),
    CASE WHEN MOD(a.AID, 20) = 0 THEN FALSE ELSE TRUE END
FROM agent_ids a
JOIN first_names f ON f.RN = 1 + MOD(a.AID, 80)
JOIN last_names l ON l.RN = 1 + MOD(FLOOR(a.AID / 80), 80)
JOIN brokerages b ON b.RN = 1 + MOD(a.AID, 6)
JOIN specializations s ON s.RN = 1 + MOD(a.AID, 8)
JOIN cities c ON c.RN = 1 + MOD(a.AID, 20);

-- Update agent listing counts from existing data
UPDATE REDFIN_DEMO.ODS.AGENTS a
SET TOTAL_ACTIVE_LISTINGS = cnt.active_cnt,
    TOTAL_SOLD = cnt.sold_cnt
FROM (
    SELECT LISTING_AGENT_ID,
           COUNT_IF(SEARCH_STATUS = 'Active') AS active_cnt,
           COUNT_IF(SEARCH_STATUS = 'Sold') AS sold_cnt
    FROM REDFIN_DEMO.ODS.LISTINGS
    GROUP BY LISTING_AGENT_ID
) cnt
WHERE a.AGENT_ID = cnt.LISTING_AGENT_ID;

-- Update LISTINGS table with agent names
UPDATE REDFIN_DEMO.ODS.LISTINGS l
SET LISTING_AGENT_NAME = a.FULL_NAME
FROM REDFIN_DEMO.ODS.AGENTS a
WHERE l.LISTING_AGENT_ID = a.AGENT_ID;

------------------------------------------------------------
-- 3. Generate BUYERS (8,000 prospective/historical buyers)
------------------------------------------------------------

INSERT INTO REDFIN_DEMO.ODS.BUYERS (BUYER_ID, FIRST_NAME, LAST_NAME, FULL_NAME, EMAIL, PHONE, PREFERRED_STATE, PREFERRED_CITY, BUDGET_MIN, BUDGET_MAX, PREFERRED_BEDROOMS, PREFERRED_PROPERTY_TYPE, IS_PRE_APPROVED, BUYER_TYPE, REGISTRATION_DATE)
WITH first_names AS (
    SELECT COLUMN1 AS FNAME, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Alex'),('Samantha'),('Jordan'),('Taylor'),('Morgan'),('Casey'),('Riley'),('Avery'),('Quinn'),('Harper'),
        ('Skyler'),('Dakota'),('Cameron'),('Reese'),('Peyton'),('Charlie'),('Rowan'),('Finley'),('Sage'),('Blake'),
        ('Drew'),('Jamie'),('Kelly'),('Pat'),('Robin'),('Dana'),('Terry'),('Jesse'),('Angel'),('Bailey'),
        ('Hayden'),('Parker'),('Addison'),('Elliot'),('Kai'),('Lennon'),('Remy'),('River'),('Phoenix'),('Ari'),
        ('Liam'),('Olivia'),('Noah'),('Ava'),('Ethan'),('Sophia'),('Mason'),('Isabella'),('Logan'),('Mia'),
        ('Lucas'),('Charlotte'),('Aiden'),('Amelia'),('Elijah'),('Luna'),('Oliver'),('Ella'),('Jack'),('Nora'),
        ('Henry'),('Lily'),('Owen'),('Grace'),('Ben'),('Chloe'),('Leo'),('Zoe'),('Nathan'),('Hannah'),
        ('Caleb'),('Stella'),('Isaac'),('Violet'),('Dylan'),('Aurora'),('Ryan'),('Hazel'),('Luke'),('Ivy')
    )
),
last_names AS (
    SELECT COLUMN1 AS LNAME, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Park'),('Cho'),('Nakamura'),('Singh'),('Patel'),('Shah'),('Rao'),('Li'),('Wong'),('Zhang'),
        ('Liu'),('Yang'),('Huang'),('Wu'),('Xu'),('Sato'),('Tanaka'),('Watanabe'),('Ito'),('Yamamoto'),
        ('Morrison'),('Campbell'),('Stewart'),('Mitchell'),('Robertson'),('Henderson'),('Ferguson'),('Murray'),('Gordon'),('Graham'),
        ('Sullivan'),('O''Brien'),('Burke'),('Kennedy'),('Walsh'),('Murphy'),('Doyle'),('Quinn'),('Lynch'),('Gallagher'),
        ('Novak'),('Kowalski'),('Bergman'),('Hansen'),('Olsen'),('Larsen'),('Johansson'),('Eriksson'),('Fischer'),('Weber'),
        ('Reyes'),('Cruz'),('Mendoza'),('Vargas'),('Castillo'),('Morales'),('Ortiz'),('Ramos'),('Delgado'),('Vega'),
        ('Stone'),('Fox'),('Reed'),('West'),('Cole'),('Lane'),('Hayes'),('Grant'),('Wells'),('Cross'),
        ('Hart'),('Rose'),('Hope'),('Bond'),('Noble'),('Strong'),('Swift'),('Blair'),('Chase'),('Frost')
    )
),
buyer_types AS (
    SELECT COLUMN1 AS BTYPE, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('First-time Buyer'),('Investor'),('Relocating'),('Upgrading'),('Downsizing')
    )
),
prop_types AS (
    SELECT COLUMN1 AS PTYPE, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Single Family Residential'),('Condo/Co-op'),('Townhouse'),('Multi-Family (2-4 Unit)'),('Manufactured/Mobile')
    )
),
cities AS (
    SELECT COLUMN1 AS CITY_NAME, COLUMN2 AS ST, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Seattle','WA'),('Portland','OR'),('Los Angeles','CA'),('San Francisco','CA'),('San Diego','CA'),
        ('Sacramento','CA'),('Tacoma','WA'),('Vancouver','WA'),('Eugene','OR'),('San Jose','CA'),
        ('Irvine','CA'),('Oakland','CA'),('Bellevue','WA'),('Olympia','WA'),('Salem','OR'),
        ('Bend','OR'),('Redmond','WA'),('Fresno','CA'),('Long Beach','CA'),('Anaheim','CA')
    )
),
buyer_ids AS (
    SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) + 50000 AS BID FROM TABLE(GENERATOR(ROWCOUNT => 8000))
)
SELECT
    b.BID, f.FNAME, l.LNAME, f.FNAME || ' ' || l.LNAME,
    LOWER(f.FNAME || '.' || l.LNAME || b.BID || '@email.com'),
    '(' || (200 + MOD(b.BID, 800))::VARCHAR || ') ' || LPAD((100 + MOD(b.BID * 11, 900))::VARCHAR, 3, '0') || '-' || LPAD((1000 + MOD(b.BID * 17, 9000))::VARCHAR, 4, '0'),
    c.ST, c.CITY_NAME,
    CASE WHEN bt.BTYPE = 'First-time Buyer' THEN 150000 + MOD(ABS(HASH(b.BID)), 250000)
         WHEN bt.BTYPE = 'Investor' THEN 200000 + MOD(ABS(HASH(b.BID)), 500000)
         ELSE 250000 + MOD(ABS(HASH(b.BID)), 400000) END,
    CASE WHEN bt.BTYPE = 'First-time Buyer' THEN 350000 + MOD(ABS(HASH(b.BID * 2)), 300000)
         WHEN bt.BTYPE = 'Investor' THEN 500000 + MOD(ABS(HASH(b.BID * 2)), 800000)
         ELSE 500000 + MOD(ABS(HASH(b.BID * 2)), 600000) END,
    1 + MOD(ABS(HASH(b.BID * 5)), 5),
    pt.PTYPE,
    CASE WHEN MOD(b.BID, 3) = 0 THEN TRUE ELSE FALSE END,
    bt.BTYPE,
    DATEADD('day', -1 * (30 + MOD(ABS(HASH(b.BID * 7)), 365)), CURRENT_DATE())
FROM buyer_ids b
JOIN first_names f ON f.RN = 1 + MOD(b.BID, 80)
JOIN last_names l ON l.RN = 1 + MOD(FLOOR(b.BID / 80), 80)
JOIN buyer_types bt ON bt.RN = 1 + MOD(b.BID, 5)
JOIN prop_types pt ON pt.RN = 1 + MOD(b.BID, 5)
JOIN cities c ON c.RN = 1 + MOD(b.BID, 20);

------------------------------------------------------------
-- 4. Generate BUYER_LISTING_MAP (buyer-listing pairs with purchase outcomes)
-- Each buyer mapped to 2-5 listings in their preferred state/budget range
-- ~10% of sold listing pairs result in purchase
------------------------------------------------------------

INSERT INTO REDFIN_DEMO.ODS.BUYER_LISTING_MAP (BUYER_ID, LISTING_ID, AGENT_ID, FIRST_INTERACTION_DATE, LAST_INTERACTION_DATE, NUM_INTERACTIONS, NUM_EMAILS, NUM_SHOWINGS, MADE_OFFER, OFFER_AMOUNT, DID_PURCHASE)
WITH buyer_listing_pairs AS (
    SELECT
        b.BUYER_ID, l.LISTING_ID, l.LISTING_AGENT_ID AS AGENT_ID,
        l.LIST_PRICE, l.SEARCH_STATUS,
        ROW_NUMBER() OVER (PARTITION BY b.BUYER_ID ORDER BY ABS(HASH(b.BUYER_ID * 1000 + l.LISTING_ID))) AS LISTING_RANK
    FROM REDFIN_DEMO.ODS.BUYERS b
    JOIN REDFIN_DEMO.ODS.LISTINGS l
        ON l.STATE_CODE = b.PREFERRED_STATE
        AND l.LIST_PRICE BETWEEN b.BUDGET_MIN * 0.7 AND b.BUDGET_MAX * 1.3
    WHERE l.SEARCH_STATUS IN ('Active', 'Sold')
),
filtered AS (
    SELECT *, 2 + MOD(ABS(HASH(BUYER_ID)), 4) AS MAX_LISTINGS
    FROM buyer_listing_pairs
    WHERE LISTING_RANK <= 2 + MOD(ABS(HASH(BUYER_ID)), 4)
)
SELECT
    BUYER_ID, LISTING_ID, AGENT_ID,
    DATEADD('day', -1 * (30 + MOD(ABS(HASH(BUYER_ID * 100 + LISTING_ID)), 180)), CURRENT_DATE()),
    DATEADD('day', -1 * MOD(ABS(HASH(BUYER_ID * 200 + LISTING_ID)), 30), CURRENT_DATE()),
    3 + MOD(ABS(HASH(BUYER_ID * 300 + LISTING_ID)), 10),
    1 + MOD(ABS(HASH(BUYER_ID * 400 + LISTING_ID)), 5),
    MOD(ABS(HASH(BUYER_ID * 500 + LISTING_ID)), 4),
    CASE WHEN MOD(ABS(HASH(BUYER_ID * 600 + LISTING_ID)), 5) = 0 THEN TRUE ELSE FALSE END,
    CASE WHEN MOD(ABS(HASH(BUYER_ID * 600 + LISTING_ID)), 5) = 0
         THEN LIST_PRICE * (0.90 + MOD(ABS(HASH(BUYER_ID * 700 + LISTING_ID)), 15) / 100.0) ELSE NULL END,
    CASE WHEN SEARCH_STATUS = 'Sold' AND LISTING_RANK = 1 AND MOD(ABS(HASH(BUYER_ID * 800 + LISTING_ID)), 8) = 0 THEN TRUE ELSE FALSE END
FROM filtered;

------------------------------------------------------------
-- 5. Generate BUYER_LISTING_ACTIVITY (individual events with emails)
------------------------------------------------------------

INSERT INTO REDFIN_DEMO.ODS.BUYER_LISTING_ACTIVITY (BUYER_ID, LISTING_ID, AGENT_ID, ACTIVITY_TYPE, ACTIVITY_DATE, EMAIL_SUBJECT, EMAIL_BODY, OFFER_AMOUNT, SHOWING_FEEDBACK, NOTES)
WITH positive_emails AS (
    SELECT COLUMN1 AS SUBJ, COLUMN2 AS BODY, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Love this property!', 'Hi, I absolutely love this property! The layout is perfect for our family and the neighborhood is exactly what we have been looking for. When can we schedule a private showing? We are very eager to move forward quickly.'),
        ('Very interested - next steps?', 'Thank you for the tour yesterday. We were really impressed with the quality of finishes and the natural light throughout. This is at the top of our list. What are the next steps to submit an offer?'),
        ('Ready to make an offer', 'After careful consideration, we have decided this is the home for us. The backyard, updated kitchen, and proximity to good schools check all our boxes. Please let us know the best way to proceed with an offer.'),
        ('Great showing today!', 'Thank you so much for showing us the property today! We loved the open floor plan and the renovated bathrooms. The garage space is a huge plus. We would like to schedule a second visit with our parents this weekend.'),
        ('Excited about this one', 'We have been searching for months and this property really stands out. The price point is excellent for the square footage and the location is ideal for our commute. Very excited to discuss further!'),
        ('This could be the one!', 'Hi there! Just wanted to follow up after our showing. We cannot stop talking about this house. The master suite is gorgeous and the yard is perfect for our dogs. We are seriously considering making a strong offer.'),
        ('Perfect fit for us', 'We are thrilled with this property. The school district rating is excellent, the layout works perfectly for remote work, and the community amenities are fantastic. This feels like home already.'),
        ('Want to move fast', 'This property exceeded our expectations. We love the updated appliances, hardwood floors, and the mountain views from the deck. We do not want to lose this one - can we discuss offer strategy today?')
    )
),
negative_emails AS (
    SELECT COLUMN1 AS SUBJ, COLUMN2 AS BODY, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Passing on this one', 'After visiting the property, we have decided to pass. The foundation issues we noticed are concerning and the repair costs would push this well beyond our budget. We will keep looking.'),
        ('Concerns about the property', 'Hi, I wanted to share some concerns after our showing. The water damage in the basement is worrying, the HVAC system seems outdated, and the neighborhood noise level was higher than expected. This is not the right fit.'),
        ('Not what we expected', 'Unfortunately, the property did not match the listing description. The photos made it look much larger and the condition of the roof and siding needs significant work. We are disappointed and will not be proceeding.'),
        ('Price too high for condition', 'While the location is decent, we feel the asking price is too high given the amount of deferred maintenance. The kitchen and bathrooms need complete renovation. We cannot justify this investment at the current price point.'),
        ('Decided against it', 'We have decided to go in a different direction. The lot is smaller than we need, the street traffic is concerning for our children, and comparable homes in the area are priced lower. Thank you for your time.'),
        ('Too many issues', 'After our second visit and the inspection report, we are walking away. The electrical panel needs replacement, there is evidence of pest damage, and the septic system is a concern. This is too risky for us.'),
        ('Not proceeding', 'Thank you for your patience but we will not be making an offer. The HOA fees are too high, the parking situation is inadequate, and the unit feels too cramped for our needs.'),
        ('Withdrawing interest', 'We regret to inform you that we are withdrawing our interest. After reviewing the HOA financials and learning about the upcoming special assessment, this property no longer fits our budget.')
    )
),
neutral_emails AS (
    SELECT COLUMN1 AS SUBJ, COLUMN2 AS BODY, ROW_NUMBER() OVER (ORDER BY COLUMN1) AS RN FROM (VALUES
        ('Questions about the property', 'Hi, could you provide more details about the property? Specifically, we would like to know about the school district ratings, recent comparable sales in the area, and any known issues with the home.'),
        ('Requesting more information', 'Thank you for listing this property. We are considering several options and would appreciate additional information about the HOA fees, any recent renovations, and the age of the roof and major systems.'),
        ('Scheduling inquiry', 'We are interested in viewing this property. Could you let us know available times for a showing this week? Also, is there a disclosure statement we could review beforehand?'),
        ('Comparing options', 'We are currently evaluating this property alongside a few others in the area. Could you provide the complete property history and any recent inspection reports? We want to make a well-informed decision.'),
        ('Follow-up questions', 'Thanks for the showing. We have a few follow-up questions about the utility costs, property tax history, and whether the seller is open to any contingencies. We are still in our evaluation phase.'),
        ('General inquiry', 'Hello, we noticed this listing and would like to learn more. What is the current status? Are there any other offers pending? We are pre-approved and exploring options in this price range.'),
        ('Need more time', 'Thank you for the information you sent over. We are still reviewing everything and comparing with other properties. We should have a decision within the next week or two. Will keep you posted.'),
        ('Market question', 'Hi, quick question about this listing - how long has it been on the market and have there been any price reductions? We are trying to gauge the level of competition before deciding on our approach.')
    )
),
expanded AS (
    SELECT
        m.BUYER_ID, m.LISTING_ID, m.AGENT_ID, m.FIRST_INTERACTION_DATE, m.LAST_INTERACTION_DATE,
        m.NUM_INTERACTIONS, m.MADE_OFFER, m.OFFER_AMOUNT AS MAP_OFFER_AMT, m.DID_PURCHASE,
        g.SEQ AS EVENT_NUM
    FROM REDFIN_DEMO.ODS.BUYER_LISTING_MAP m,
         LATERAL (SELECT SEQ4() + 1 AS SEQ FROM TABLE(GENERATOR(ROWCOUNT => 12))) g
    WHERE g.SEQ <= m.NUM_INTERACTIONS
),
with_types AS (
    SELECT e.*,
        CASE
            WHEN e.EVENT_NUM = e.NUM_INTERACTIONS AND e.MADE_OFFER THEN 'offer'
            WHEN MOD(ABS(HASH(e.BUYER_ID * 1000 + e.LISTING_ID * 100 + e.EVENT_NUM)), 100) < 30 THEN 'email'
            WHEN MOD(ABS(HASH(e.BUYER_ID * 1000 + e.LISTING_ID * 100 + e.EVENT_NUM)), 100) < 50 THEN 'showing'
            WHEN MOD(ABS(HASH(e.BUYER_ID * 1000 + e.LISTING_ID * 100 + e.EVENT_NUM)), 100) < 75 THEN 'click'
            WHEN MOD(ABS(HASH(e.BUYER_ID * 1000 + e.LISTING_ID * 100 + e.EVENT_NUM)), 100) < 85 THEN 'save'
            WHEN MOD(ABS(HASH(e.BUYER_ID * 1000 + e.LISTING_ID * 100 + e.EVENT_NUM)), 100) < 92 THEN 'inquiry'
            WHEN MOD(ABS(HASH(e.BUYER_ID * 1000 + e.LISTING_ID * 100 + e.EVENT_NUM)), 100) < 97 THEN 'open_house_visit'
            ELSE 'virtual_tour'
        END AS ATYPE,
        DATEADD('day',
            FLOOR(DATEDIFF('day', e.FIRST_INTERACTION_DATE, e.LAST_INTERACTION_DATE) * (e.EVENT_NUM - 1) / GREATEST(e.NUM_INTERACTIONS - 1, 1)),
            e.FIRST_INTERACTION_DATE
        ) AS ADATE
    FROM expanded e
)
SELECT
    t.BUYER_ID, t.LISTING_ID, t.AGENT_ID, t.ATYPE, t.ADATE,
    CASE WHEN t.ATYPE = 'email' THEN
        CASE WHEN t.DID_PURCHASE OR (t.MADE_OFFER AND MOD(t.EVENT_NUM, 3) != 0) THEN pe.SUBJ
             WHEN MOD(ABS(HASH(t.BUYER_ID * 2000 + t.EVENT_NUM)), 3) = 0 THEN ne.SUBJ
             ELSE nue.SUBJ END ELSE NULL END,
    CASE WHEN t.ATYPE = 'email' THEN
        CASE WHEN t.DID_PURCHASE OR (t.MADE_OFFER AND MOD(t.EVENT_NUM, 3) != 0) THEN pe.BODY
             WHEN MOD(ABS(HASH(t.BUYER_ID * 2000 + t.EVENT_NUM)), 3) = 0 THEN ne.BODY
             ELSE nue.BODY END ELSE NULL END,
    CASE WHEN t.ATYPE = 'offer' THEN t.MAP_OFFER_AMT ELSE NULL END,
    CASE WHEN t.ATYPE = 'showing' THEN
        CASE WHEN t.DID_PURCHASE THEN 'Loved the property. Ready to move forward.'
             WHEN MOD(ABS(HASH(t.BUYER_ID * 3000 + t.EVENT_NUM)), 3) = 0 THEN 'Some concerns about condition.'
             ELSE 'Nice property, need to compare with others.' END ELSE NULL END,
    NULL
FROM with_types t
LEFT JOIN positive_emails pe ON pe.RN = 1 + MOD(ABS(HASH(t.BUYER_ID * 5000 + t.EVENT_NUM)), 8)
LEFT JOIN negative_emails ne ON ne.RN = 1 + MOD(ABS(HASH(t.BUYER_ID * 6000 + t.EVENT_NUM)), 8)
LEFT JOIN neutral_emails nue ON nue.RN = 1 + MOD(ABS(HASH(t.BUYER_ID * 7000 + t.EVENT_NUM)), 8);

------------------------------------------------------------
-- 6. Sentiment Analysis using CORTEX.SENTIMENT()
------------------------------------------------------------

UPDATE REDFIN_DEMO.ODS.BUYER_LISTING_ACTIVITY
SET EMAIL_SENTIMENT_SCORE = SNOWFLAKE.CORTEX.SENTIMENT(EMAIL_BODY)
WHERE EMAIL_BODY IS NOT NULL;

------------------------------------------------------------
-- 7. Create ML Training View
------------------------------------------------------------

CREATE OR REPLACE VIEW REDFIN_DEMO.ODS.PROPENSITY_TRAINING_V AS
WITH activity_agg AS (
    SELECT
        BUYER_ID, LISTING_ID,
        COUNT(*) AS total_interactions,
        COUNT_IF(ACTIVITY_TYPE = 'email') AS email_count,
        COUNT_IF(ACTIVITY_TYPE = 'showing') AS showing_count,
        COUNT_IF(ACTIVITY_TYPE = 'click') AS click_count,
        COUNT_IF(ACTIVITY_TYPE = 'save') AS save_count,
        COUNT_IF(ACTIVITY_TYPE = 'offer') AS offer_count,
        COUNT_IF(ACTIVITY_TYPE = 'inquiry') AS inquiry_count,
        COUNT_IF(ACTIVITY_TYPE = 'open_house_visit') AS open_house_count,
        COUNT_IF(ACTIVITY_TYPE = 'virtual_tour') AS virtual_tour_count,
        COALESCE(AVG(EMAIL_SENTIMENT_SCORE), 0) AS avg_sentiment,
        COALESCE(MAX(EMAIL_SENTIMENT_SCORE), 0) AS max_sentiment,
        COALESCE(MIN(EMAIL_SENTIMENT_SCORE), 0) AS min_sentiment,
        MAX(OFFER_AMOUNT) AS max_offer_amount,
        DATEDIFF('day', MIN(ACTIVITY_DATE), MAX(ACTIVITY_DATE)) AS engagement_days
    FROM REDFIN_DEMO.ODS.BUYER_LISTING_ACTIVITY
    GROUP BY BUYER_ID, LISTING_ID
)
SELECT
    m.BUYER_ID, m.LISTING_ID,
    a.total_interactions, a.email_count, a.showing_count, a.click_count,
    a.save_count, a.offer_count, a.inquiry_count, a.open_house_count, a.virtual_tour_count,
    a.avg_sentiment, a.max_sentiment, a.min_sentiment, a.engagement_days,
    CASE WHEN a.max_offer_amount IS NOT NULL AND l.LIST_PRICE > 0
         THEN a.max_offer_amount / l.LIST_PRICE ELSE 0 END AS offer_to_list_ratio,
    CASE WHEN l.LIST_PRICE BETWEEN b.BUDGET_MIN AND b.BUDGET_MAX THEN 1 ELSE 0 END AS budget_fit,
    CASE WHEN l.NUM_BEDROOMS >= b.PREFERRED_BEDROOMS THEN 1 ELSE 0 END AS bedroom_match,
    CASE WHEN b.IS_PRE_APPROVED THEN 1 ELSE 0 END AS is_pre_approved,
    CASE WHEN m.MADE_OFFER THEN 1 ELSE 0 END AS made_offer_flag,
    CASE WHEN m.DID_PURCHASE THEN 'TRUE' ELSE 'FALSE' END AS DID_PURCHASE
FROM REDFIN_DEMO.ODS.BUYER_LISTING_MAP m
JOIN activity_agg a ON a.BUYER_ID = m.BUYER_ID AND a.LISTING_ID = m.LISTING_ID
JOIN REDFIN_DEMO.ODS.BUYERS b ON b.BUYER_ID = m.BUYER_ID
JOIN REDFIN_DEMO.ODS.LISTINGS l ON l.LISTING_ID = m.LISTING_ID;

------------------------------------------------------------
-- 8. Train Propensity-to-Buy ML Classification Model
------------------------------------------------------------

CREATE OR REPLACE SNOWFLAKE.ML.CLASSIFICATION REDFIN_DEMO.ANALYTICS.PROPENSITY_MODEL(
    INPUT_DATA => SYSTEM$REFERENCE('VIEW', 'REDFIN_DEMO.ODS.PROPENSITY_TRAINING_V'),
    TARGET_COLNAME => 'DID_PURCHASE'
);

-- Verify model metrics
CALL REDFIN_DEMO.ANALYTICS.PROPENSITY_MODEL!SHOW_EVALUATION_METRICS();

------------------------------------------------------------
-- 9. Score all buyer-listing pairs with propensity
------------------------------------------------------------

UPDATE REDFIN_DEMO.ODS.BUYER_LISTING_MAP m
SET PROPENSITY_SCORE = p.PROB_TRUE
FROM (
    SELECT
        BUYER_ID, LISTING_ID,
        REDFIN_DEMO.ANALYTICS.PROPENSITY_MODEL!PREDICT(
            INPUT_DATA => OBJECT_CONSTRUCT(
                'TOTAL_INTERACTIONS', TOTAL_INTERACTIONS,
                'EMAIL_COUNT', EMAIL_COUNT,
                'SHOWING_COUNT', SHOWING_COUNT,
                'CLICK_COUNT', CLICK_COUNT,
                'SAVE_COUNT', SAVE_COUNT,
                'OFFER_COUNT', OFFER_COUNT,
                'INQUIRY_COUNT', INQUIRY_COUNT,
                'OPEN_HOUSE_COUNT', OPEN_HOUSE_COUNT,
                'VIRTUAL_TOUR_COUNT', VIRTUAL_TOUR_COUNT,
                'AVG_SENTIMENT', AVG_SENTIMENT,
                'MAX_SENTIMENT', MAX_SENTIMENT,
                'MIN_SENTIMENT', MIN_SENTIMENT,
                'ENGAGEMENT_DAYS', ENGAGEMENT_DAYS,
                'OFFER_TO_LIST_RATIO', OFFER_TO_LIST_RATIO,
                'BUDGET_FIT', BUDGET_FIT,
                'BEDROOM_MATCH', BEDROOM_MATCH,
                'IS_PRE_APPROVED', IS_PRE_APPROVED,
                'MADE_OFFER_FLAG', MADE_OFFER_FLAG
            )
        ):probability:TRUE::FLOAT AS PROB_TRUE
    FROM REDFIN_DEMO.ODS.PROPENSITY_TRAINING_V
) p
WHERE m.BUYER_ID = p.BUYER_ID AND m.LISTING_ID = p.LISTING_ID;
