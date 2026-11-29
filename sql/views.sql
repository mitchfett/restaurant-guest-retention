-- Views shared by the analysis queries. Created by src/retention/analyze.py.

-- Profiles with at least one visit (a handful of empty profiles exist in the Guestbook export).
DROP VIEW IF EXISTS known_guests;
CREATE VIEW known_guests AS
SELECT *,
       substr(first_visit_day, 1, 4) || 'Q' || ((CAST(substr(first_visit_day, 6, 2) AS INT) + 2) / 3) AS first_quarter
FROM guests
WHERE total_visits > 0;

-- One row per person: profiles sharing a phone number are merged, so duplicates
-- don't inflate the count of one-visit guests.
DROP VIEW IF EXISTS people;
CREATE VIEW people AS
SELECT COALESCE(phone_hash, guest_id) AS person,
       SUM(total_visits)              AS visits,
       SUM(lifetime_spend)            AS spend,
       MAX(last_visit_day)            AS last_visit_day
FROM known_guests
GROUP BY person;

DROP VIEW IF EXISTS payments_q;
CREATE VIEW payments_q AS
SELECT *,
       substr(order_day, 1, 4) || 'Q' || ((CAST(substr(order_day, 6, 2) AS INT) + 2) / 3) AS quarter
FROM payments;

-- The store's weekly ledger, by quarter of the week's start. Covers DoorDash before Toast did.
DROP VIEW IF EXISTS ledger_q;
CREATE VIEW ledger_q AS
SELECT *,
       substr(week_start, 1, 4) || 'Q' || ((CAST(substr(week_start, 6, 2) AS INT) + 2) / 3) AS quarter,
       in_house + uber + doordash AS total
FROM sales_weekly;
