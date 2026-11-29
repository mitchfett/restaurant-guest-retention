# Restaurant Guest Retention: one pizzeria's Toast data

How many of a restaurant's guests can it identify, how many come back, and where is the revenue it can't reach again? This answers those questions from 2.5 years of a real franchise pizzeria's Toast POS data: the author's own store, used with the franchisor's approval. It is framed for **Owner.com**, whose products (direct ordering, branded app, loyalty, automated email marketing) target exactly these gaps.

Part of a series: [Project 1 + 2: Restaurant Prospect Intelligence](https://github.com/mitchfett/local-business-prospect-scoring) found that retention, not ordering, was the opening at the top-ranked prospect. This project measures that gap from the inside of a real restaurant.

> Published as percentages and indexes only. No guest names, phone numbers, emails or card details are loaded or stored. See [Data handling](#data-handling).

![Left: share of sales by channel, 2025 Q1 to 2026 Q3: DoorDash rises to 30%; online pickup reaches 14% and online delivery 8% as phone delivery falls to 5%. Right: new identifiable guests indexed to mid-2025 = 100, down to 85 per dollar of in-house sales and 65 per in-house order.](docs/capture_vs_channels.svg)

## Findings

1. **About 1 in 4 orders (26%) comes from a guest the store can identify.** Those are its larger orders: a known guest's visit is 1.8× the average order. Walk-in pickup, the biggest channel, is almost entirely anonymous.
2. **DoorDash grew; in-house sales didn't.** Delivery apps have been 20–30% of sales since the first full quarter after opening, and DoorDash's share rose from about 22% in 2025 to about 30% in 2026 while in-house sales stayed flat. Online pickup replaced phoned-in pickup (pickup overall held steady), but the store's own delivery, phone plus online, fell from about 16% to 11–13% of sales as DoorDash grew. New identifiable guests per dollar of in-house sales fell about 15%, even though online ordering captures email for about 80% of new guests.
3. **70% of identified guests order once.** This counts only visits tied to a phone number or email, so the true repeat rate is higher. The top 20% of identified guests account for 58% of their spend. Repeat guests return about every 109 days, so the POS's default "lapsed after 30 days" overstates churn for a pizzeria. The "three-visit rule" holds in this data: 40% of first-time guests come back, then 56%, 62% and 76% at each later step.

   ![Of 100 first-time guests, 40 come back for a second visit, 23 a third, 14 a fourth and 8 a sixth; the chance of returning rises with each visit.](docs/visit_ladder.svg)
4. **Lapsed regulars are a ready-made win-back list.** They are 18% of known guests and 31% of known-guest spend.
5. **Only 15% of known guests can be emailed.** 41% gave an email but have no opt-in on record. New guests opted in at 75–85% until the week of April 21, 2026, then at near 0%: the checkout box is now unticked by default, and nothing gives guests a reason to tick it.
6. **DoorDash fees equal 6–11% of total store sales,** at 28% of sales and the owner-reported 20–40% total take. The fees on one average DoorDash order come to more than a whole three-visit welcome program costs per guest.

Full write-up, the Owner.com mapping and limits: **[reports/findings.md](reports/findings.md)**.

## How it works

```
Toast, ledger ─► ingest.py ─► SQLite ─► sql/views.sql + sql/queries.sql ─► analyze.py ─► public_summary.json ─► chart.py
 (local only)    drops names,   (local)    known_guests, people (merged        shares, ratios,   (committed)          docs/*.svg
                 card digits;              by phone hash), payments_q          indexes only
                 hashes phone/email
```

| Export from Toast | Covers | Used for |
|---|---|---|
| Sales summary (by day) | May 2024 – Nov 2026, every order | Total orders and net sales |
| Payment details | Nov 2024 – Nov 2026, one row per payment | Channel mix: in store, phone delivery, own online, DoorDash |
| Guestbook | Every guest profile as of 2026-11-28 | First and last visit, visit count, lifetime spend, email status |
| The store's weekly sales ledger (Excel) | Aug 2023 – Nov 2026, every week | In-house, Uber Eats and DoorDash sales, including DoorDash before Toast recorded it |

The analysis is SQL: views in [`sql/views.sql`](sql/views.sql) (known guests, people merged across duplicate profiles, payments by quarter) and named queries in [`sql/queries.sql`](sql/queries.sql) (cohorts, capture rate, recency, spend concentration, lapsed regulars, channel mix). `analyze.py` runs them and turns the results into shares.

## Run it

```
pip install -r requirements.txt
# put Toast exports in data/raw/toast/: PaymentDetails_*.csv, SalesSummary_*.zip, guest-list*.zip
# optional: a weekly sales ledger in data/raw/ledger/*.xlsx (columns POS, DD Sales, Uber Sales; see ledger.py)
python -m src.retention.ingest     # -> database/toast.db
python -m src.retention.analyze    # -> data/processed/public_summary.json (+ a private file with dollar figures, kept local)
python -m src.retention.chart      # -> docs/capture_vs_channels.svg
python -m src.retention.ladder_chart  # -> docs/visit_ladder.svg
python -m src.retention.export_bi     # -> exports/powerbi/*.csv for a Power BI dashboard (see docs/powerbi.md)
python -m pytest
```

Works for any Toast restaurant with the same three exports. Channel grouping is in `CHANNEL` in `src/retention/ingest.py`.

## Data handling

- **Never loaded:** guest names, card last-4 digits, card brand, and the ledger's wage columns.
- **Hashed on the way in:** phone and email become salted SHA-256 hashes, used only to merge duplicate profiles. The salt stays on the analyst's machine.
- **Never committed:** raw exports, the database and the salt (`.gitignore`). Tests check that no name, phone, email or card digits reach the database, and that the public summary contains no dollar amounts.
- **Published:** percentages, ratios and indexes only, with the franchisor's approval. The store is not named.

## Limits

- **No per-visit guest history.** The Guestbook gives first visit, last visit and visit count, so cohort repeat rates are right-censored. Compare cohorts of similar age.
- **Spend definitions differ.** Guest lifetime spend may include tax and tip; order totals are net sales.
- **Coverage changes:** the store has used DoorDash since December 2023, but DoorDash orders appear in Toast only from October 2025 (before that they came through a separate tablet). The store's weekly ledger fills that gap for sales, so channel shares use it; order counts before October 2025 still leave DoorDash out, so the 26% identified share is slightly high for that period. Some 2025 walk-in pickups were rung up as "Dine In".
- **One store.** It shows what the data looks like and which questions to ask, not what every restaurant would see.
