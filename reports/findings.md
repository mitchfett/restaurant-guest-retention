# 04 Guest retention and lifetime value: one franchise pizzeria's Toast data

**Question:** for a real restaurant, how many guests can it identify, how many come back, and what does that mean for the products Owner.com sells?

**Data:** the author's own franchise pizzeria in Metro Vancouver, from its Toast POS (franchisor approved use; published as percentages and indexes only).

| Export | Covers | Used for |
|---|---|---|
| Sales summary, by day | May 2024 – Nov 2026 (every order) | Total orders and net sales |
| Payment details | Nov 2024 – Nov 2026 (one row per payment) | Channel mix: in store, phone delivery, own online ordering, DoorDash |
| Guestbook | All guest profiles as of 2026-11-28 | First and last visit, visit count, lifetime spend, email status |

Code: `python -m src.retention.ingest` then `python -m src.retention.analyze` (queries in `sql/`). Names, card digits and card brand are never loaded; phone and email are stored only as salted hashes. Output: `data/processed/public_summary.json`.

## Findings

### 1. The store can identify about 1 in 4 of its orders

Known-guest visits are **26%** of all orders. A Toast guest profile exists only when an order carries a phone number or email: online orders and phone delivery do, walk-in pickup usually doesn't.

The orders the store *can* identify are its larger ones. A known guest's average visit is **1.8×** the average order. By channel (2026, average payment, in store = 1.0):

| Channel | Ticket index | Guest identified? |
|---|---:|---|
| Phone delivery | 3.8 | Yes (phone) |
| Own online ordering | 2.35 | Yes (phone and email) |
| DoorDash | 1.9 | No: DoorDash keeps the guest |
| In store / pickup | 1.0 | Usually not |

### 2. Growth came through channels where the guest is anonymous

| Quarter | DoorDash | In store | Phone delivery | Own online | New known guests per 100 non-DoorDash orders |
|---|---:|---:|---:|---:|---:|
| 2025 Q2 | – | 90% | 10% | – | 17.1 |
| 2025 Q3 | – | 90% | 10% | – | 17.0 |
| 2025 Q4 | 11% | 83% | 6% | – | 11.4 |
| 2026 Q1 | 20% | 68% | 3% | 10% | 10.9 |
| 2026 Q2 | 20% | 65% | 2% | 12% | 10.3 |
| 2026 Q3 | 21% | 63% | 2% | 14% | 11.1 |

*Share of payments by channel. DoorDash was connected to Toast in October 2025 (before that it ran on a separate tablet, so earlier quarters undercount total orders). Toast online ordering launched in January 2026.*

Online ordering now captures email for about **80%** of new guests (up from about 65% in 2025). But the number of new known guests stayed flat while order volume rose, so the share of the business the store can reach again fell by about a third. Phone delivery fell as online ordering grew (likely the same guests switching, which this data can't confirm), so those guests stay identified. The growth came through DoorDash and walk-in pickup, where guests aren't identified.

### 3. Most known guests order once, and a few carry the revenue

After merging 200 duplicate profiles that share a phone number:

- **70%** of known guests have one visit; **30%** came back; **7%** have five or more.
- The top **10%** of guests account for **42%** of known-guest spend, and the top **20%** for **57%**.
- Guests with five or more visits are 6% of profiles and 28% of spend.
- Repeat guests come back about every **109 days** on average, so Toast's default "lapsed after 30 days" overstates churn for a pizzeria. This report uses 180 days.

### 4. A defined win-back list: lapsed regulars

**18%** of known guests are regulars (2+ visits) who haven't ordered in over 180 days. They account for **31%** of all known-guest spend. That makes a specific, reachable list for a win-back campaign, if the store can message them.

### 5. The store can email only 15% of its known guests

| Email status | Share of known guests |
|---|---:|
| Subscribed | 15% |
| Email on file, never asked to opt in | 41% |
| Unsubscribed | 9% |
| No email | 35% |

None are subscribed to SMS. The opt-in rate among new guests rose from under 10% in 2025 to **58%** in 2026 Q1, then fell to **5%** by 2026 Q3, while email capture stayed near 80%. That pattern suggests a change in how the opt-in is offered at checkout rather than in the guests. It is being checked with the store.

### 6. DoorDash's cost, in context

Over the last 12 months DoorDash was **20%** of payments and **27%** of sales. At the owner-reported take of 20% commission, up to about 40% with fees and marketing, DoorDash fees equal **5–11% of the store's total sales**.

## What this means for Owner.com

This store already has its own online ordering through Toast, so the opportunity here is **retention, not ordering**, the same pattern as the #1 prospect in [Project 1's report 03](https://github.com/mitchfett/local-business-prospect-scoring/blob/main/reports/03_deep_dive_uncle_fatihs.md). Mapped to Owner's listed products:

| Gap found | Owner product |
|---|---|
| 41% of known guests have an email but were never asked to opt in; opt-in fell to 5% | AI-powered email marketing, with opt-in at checkout |
| 18% of guests are lapsed regulars holding 31% of known-guest spend | Automated win-back campaigns; loyalty and rewards |
| DoorDash is 27% of sales at a 20–40% take, and keeps the guest | Branded app and direct ordering to move repeat DoorDash guests to an owned channel |
| 74% of orders are anonymous, mostly walk-in pickup | Loyalty sign-up at pickup, which turns anonymous orders into known guests |

**Caution:** this is one store. It shows what the data looks like and which questions to ask a prospect, not what every restaurant would see. SMS marketing is not yet available from Owner in Canada.

## Limits

- **No order-level guest history.** The Guestbook gives first visit, last visit and visit count, not each visit's date. Cohort repeat rates are right-censored, so newer cohorts look worse partly because they've had less time. Compare cohorts of similar age.
- **Spend definitions differ.** Toast's lifetime spend may include tax and tip; order totals are net sales. Ratios between the two are approximate.
- **Coverage changes over time.** DoorDash orders only appear in Toast from October 2025, and some 2025 walk-in pickups were rung up as "Dine In".
- **Guest profiles depend on staff habits** (whether a phone number is taken at pickup), so capture rates partly measure process, not guests.
