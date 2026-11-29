-- Analysis queries. Each starts with "-- name: <key>" and is run by src/retention/analyze.py.
-- Parameters: :as_of (Guestbook export date), :lapsed_days (days without an order before a regular counts as lapsed).

-- name: window
-- Every order the store took, from Toast's daily sales summary.
SELECT MIN(day) AS first_day, MAX(day) AS last_day, SUM(orders) AS orders, SUM(net_sales) AS net_sales
FROM sales_daily;

-- name: known_guests
SELECT COUNT(*) AS guests, SUM(total_visits) AS visits, SUM(lifetime_spend) AS spend,
       SUM(lifetime_spend) / SUM(total_visits) AS spend_per_visit
FROM known_guests;

-- name: merged
SELECT COUNT(*) AS people,
       AVG(visits = 1)  AS one_visit_share,
       AVG(visits >= 2) AS repeat_share,
       AVG(visits >= 5) AS five_plus_share,
       AVG(spend)       AS avg_lifetime_spend
FROM people;

-- name: visit_distribution
-- Per person (duplicate profiles merged), like the shares in "merged".
SELECT CASE WHEN visits >= 5 THEN '5+' ELSE CAST(visits AS TEXT) END AS visits,
       COUNT(*) AS guests, SUM(spend) AS spend
FROM people
GROUP BY 1
ORDER BY 1;

-- name: spend_deciles
-- How concentrated spend is: decile 1 = the top 10% of people (duplicate profiles merged) by lifetime spend.
WITH ranked AS (
    SELECT spend, NTILE(10) OVER (ORDER BY spend DESC) AS decile
    FROM people
)
SELECT decile, SUM(spend) AS spend FROM ranked GROUP BY decile ORDER BY decile;

-- name: repeat_gap_days
-- Average days between visits for repeat guests: (last - first) spread over (visits - 1) gaps.
SELECT AVG(julianday(last_visit_day) - julianday(first_visit_day)) / (AVG(total_visits) - 1) AS days
FROM known_guests
WHERE total_visits >= 2;

-- name: recency
SELECT CASE WHEN d <= 30 THEN '0-30' WHEN d <= 90 THEN '31-90' WHEN d <= 180 THEN '91-180'
            WHEN d <= 365 THEN '181-365' ELSE '365+' END AS days_since_last,
       COUNT(*) AS guests, SUM(total_visits >= 2) AS repeat_guests, SUM(lifetime_spend) AS spend
FROM (SELECT *, julianday(:as_of) - julianday(last_visit_day) AS d FROM known_guests)
GROUP BY 1;

-- name: lapsed_regulars
-- The win-back list: guests who came at least twice but not in the last :lapsed_days days.
SELECT COUNT(*) AS guests, SUM(lifetime_spend) AS spend,
       SUM(lifetime_spend) / SUM(total_visits) AS spend_per_visit
FROM known_guests
WHERE total_visits >= 2
  AND julianday(:as_of) - julianday(last_visit_day) > :lapsed_days;

-- name: email_reach
SELECT CASE WHEN email_pref = 'SUBSCRIBED'   THEN 'subscribed'
            WHEN email_pref = 'UNSUBSCRIBED' THEN 'unsubscribed'
            WHEN has_email = 1               THEN 'email on file, no opt-in recorded'
            ELSE 'no email' END AS status,
       COUNT(*) AS guests
FROM known_guests
GROUP BY 1;

-- name: cohorts
-- First-visit cohorts. Right-censored: newer cohorts have had less time to come back.
SELECT first_quarter AS quarter,
       COUNT(*)                       AS new_guests,
       AVG(has_email)                 AS email_share,
       AVG(email_pref = 'SUBSCRIBED') AS subscribed_share,
       AVG(total_visits >= 2)         AS repeat_share,
       AVG(lifetime_spend)            AS avg_lifetime_spend,
       CAST((julianday(:as_of) - julianday(MAX(first_visit_day))) / 30.4 AS INT) AS min_months_observed
FROM known_guests
GROUP BY first_quarter
ORDER BY first_quarter;

-- name: capture_by_quarter
-- How many new identifiable guests the store gains per 100 orders it could have identified
-- (DoorDash orders excluded: DoorDash keeps the guest's details).
WITH new_guests AS (
    SELECT first_quarter AS quarter, COUNT(*) AS n FROM known_guests GROUP BY first_quarter
), orders AS (
    SELECT quarter, COUNT(*) AS payments, SUM(channel != 'doordash') AS non_dd
    FROM payments_q GROUP BY quarter
)
SELECT o.quarter, g.n AS new_guests, o.non_dd AS non_doordash_payments,
       100.0 * g.n / o.non_dd AS new_guests_per_100
FROM orders o JOIN new_guests g USING (quarter)
ORDER BY o.quarter;

-- name: channel_mix
SELECT quarter, channel, COUNT(*) AS payments, SUM(amount) AS amount
FROM payments_q
GROUP BY quarter, channel
ORDER BY quarter, channel;

-- name: ticket_2026
SELECT channel, COUNT(*) AS payments, AVG(amount) AS avg_payment
FROM payments
WHERE order_day >= '2026-01-01'
GROUP BY channel;

-- name: last_12m
SELECT SUM(amount) AS total,
       SUM(CASE WHEN channel = 'doordash' THEN amount END) AS doordash,
       SUM(channel = 'doordash') AS dd_payments,
       COUNT(*) AS payments
FROM payments
WHERE order_day > date(:as_of, '-12 months');

-- name: ledger_quarterly
-- Sales by channel from the store's own ledger, every quarter since opening.
SELECT quarter, COUNT(*) AS weeks,
       SUM(in_house) AS in_house, SUM(uber) AS uber, SUM(doordash) AS doordash, SUM(total) AS total
FROM ledger_q
GROUP BY quarter
ORDER BY quarter;

-- name: in_house_split
-- How in-house payments split between walk-in/pickup, phone delivery, online pickup and online delivery (Toast).
SELECT quarter,
       CASE dining_option WHEN 'Online Pickup'   THEN 'online_pickup'
                          WHEN 'Online Delivery' THEN 'online_delivery'
                          ELSE channel END AS channel,
       SUM(amount) AS amount
FROM payments_q
WHERE channel IN ('in_store', 'own_delivery_phone', 'own_online')
GROUP BY 1, 2;

-- name: capture_vs_sales
-- New identifiable guests against in-house sales (ledger), not just order counts: a run of
-- small tickets (by-the-slice sales from Oct 2025) raises the order count without adding much business.
WITH new_guests AS (
    SELECT first_quarter AS quarter, COUNT(*) AS n FROM known_guests GROUP BY first_quarter
)
SELECT l.quarter, g.n AS new_guests, SUM(l.in_house) AS in_house, 1000.0 * g.n / SUM(l.in_house) AS per_1000
FROM ledger_q l JOIN new_guests g USING (quarter)
GROUP BY l.quarter
ORDER BY l.quarter;

-- name: ledger_last_52w
SELECT SUM(doordash) AS doordash, SUM(total) AS total
FROM ledger_q
WHERE week_start > date(:as_of, '-364 days');

-- name: visit_ladder
-- How many people reach each visit count, among people whose first visit was before :ladder_cutoff
-- (so everyone has had time to come back). Duplicate profiles merged by phone, as in "people".
WITH p AS (
    SELECT COALESCE(phone_hash, guest_id) AS person, SUM(total_visits) AS visits, MIN(first_visit_day) AS first_day
    FROM known_guests
    GROUP BY person
)
SELECT COUNT(*) AS people,
       SUM(visits >= 2) AS v2, SUM(visits >= 3) AS v3, SUM(visits >= 4) AS v4,
       SUM(visits >= 5) AS v5, SUM(visits >= 6) AS v6
FROM p
WHERE first_day < :ladder_cutoff;
