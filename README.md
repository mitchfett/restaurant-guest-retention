# Restaurant Guest Retention: one pizzeria's Toast data

How many of a restaurant's guests can it identify, how many come back, and where is the revenue it can't reach again? This answers those questions from 2.5 years of a real franchise pizzeria's Toast POS data: the author's own store, used with the franchisor's approval. It is framed for **Owner.com**, whose products (direct ordering, branded app, loyalty, automated email marketing) target exactly these gaps.

Part of a series: [Project 1 + 2: Restaurant Prospect Intelligence](https://github.com/mitchfett/local-business-prospect-scoring) found that retention, not ordering, was the opening at the top-ranked prospect. This project measures that gap from the inside of a real restaurant.

> Published as percentages and indexes only. No guest names, phone numbers, emails or card details are loaded or stored. See [Data handling](#data-handling).

![Left: share of payments by channel, 2025 Q1 to 2026 Q3. DoorDash appears only from 2025 Q4, when it was connected to Toast. Right: new identifiable guests per 100 non-DoorDash orders, falling from 20 to about 11.](docs/capture_vs_channels.svg)

## Findings

1. **About 1 in 4 orders (26%) comes from a guest the store can identify.** Those are its larger orders: a known guest's visit is 1.8× the average order. Walk-in pickup, the biggest channel, is almost entirely anonymous.
2. **Order growth came through walk-in pickup, where the guest is anonymous.** Non-DoorDash orders rose about a third from late 2025 while new known guests stayed flat, so new known guests per 100 non-DoorDash orders fell from about 17 to about 11. Toast online ordering captures email for about 80% of new guests, but it mostly replaced phone delivery. DoorDash, which the store has used since 2023, is about 20% of payments once it is recorded in Toast (from Q4 2025), and keeps those guests.
3. **70% of identified guests order once.** This counts only visits tied to a phone number or email, so the true repeat rate is higher. The top 20% of identified guests account for 58% of their spend. Repeat guests return about every 109 days, so the POS's default "lapsed after 30 days" overstates churn for a pizzeria.
4. **Lapsed regulars are a ready-made win-back list.** They are 18% of known guests and 31% of known-guest spend.
5. **Only 15% of known guests can be emailed.** 41% gave an email but were never asked to opt in, and the opt-in rate among new guests fell from 58% to 5% within 2026 while email capture held at about 80%.
6. **DoorDash fees equal 5–11% of total store sales,** at the owner-reported 20–40% total take.

Full write-up, the Owner.com mapping and limits: **[reports/findings.md](reports/findings.md)**.

## How it works

```
Toast exports ─► ingest.py ─► SQLite ─► sql/views.sql + sql/queries.sql ─► analyze.py ─► public_summary.json ─► chart.py
 (local only)    drops names,   (local)    known_guests, people (merged        shares, ratios,   (committed)          docs/*.svg
                 card digits;              by phone hash), payments_q          indexes only
                 hashes phone/email
```

| Export from Toast | Covers | Used for |
|---|---|---|
| Sales summary (by day) | May 2024 – Nov 2026, every order | Total orders and net sales |
| Payment details | Nov 2024 – Nov 2026, one row per payment | Channel mix: in store, phone delivery, own online, DoorDash |
| Guestbook | Every guest profile as of 2026-11-28 | First and last visit, visit count, lifetime spend, email status |

The analysis is SQL: views in [`sql/views.sql`](sql/views.sql) (known guests, people merged across duplicate profiles, payments by quarter) and named queries in [`sql/queries.sql`](sql/queries.sql) (cohorts, capture rate, recency, spend concentration, lapsed regulars, channel mix). `analyze.py` runs them and turns the results into shares.

## Run it

```
pip install -r requirements.txt
# put Toast exports in data/raw/toast/: PaymentDetails_*.csv, SalesSummary_*.zip, guest-list*.zip
python -m src.retention.ingest     # -> database/toast.db
python -m src.retention.analyze    # -> data/processed/public_summary.json (+ a private file with dollar figures, kept local)
python -m src.retention.chart      # -> docs/capture_vs_channels.svg
python -m pytest
```

Works for any Toast restaurant with the same three exports. Channel grouping is in `CHANNEL` in `src/retention/ingest.py`.

## Data handling

- **Never loaded:** guest names, card last-4 digits, card brand.
- **Hashed on the way in:** phone and email become salted SHA-256 hashes, used only to merge duplicate profiles. The salt stays on the analyst's machine.
- **Never committed:** raw exports, the database and the salt (`.gitignore`). Tests check that no name, phone, email or card digits reach the database, and that the public summary contains no dollar amounts.
- **Published:** percentages, ratios and indexes only, with the franchisor's approval. The store is not named.

## Limits

- **No per-visit guest history.** The Guestbook gives first visit, last visit and visit count, so cohort repeat rates are right-censored. Compare cohorts of similar age.
- **Spend definitions differ.** Guest lifetime spend may include tax and tip; order totals are net sales.
- **Coverage changes:** the store has used DoorDash since 2023, but DoorDash orders appear in Toast only from October 2025, when the integration went live (before that they came through a separate tablet). Channel shares before 2025 Q4 leave DoorDash out, and the 26% identified share is slightly high for that period. The capture rate excludes DoorDash, so it is unaffected. Some 2025 walk-in pickups were rung up as "Dine In".
- **One store.** It shows what the data looks like and which questions to ask, not what every restaurant would see.
