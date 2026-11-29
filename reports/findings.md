# 04 Guest retention and lifetime value: one franchise pizzeria's Toast data

**Question:** for a real restaurant, how many guests can it identify, how many come back, and what does that mean for the products Owner.com sells?

**Data:** the author's own franchise pizzeria in Metro Vancouver, from its Toast POS (franchisor approved use; published as percentages and indexes only).

| Export | Covers | Used for |
|---|---|---|
| Sales summary, by day | May 2024 – Nov 2026 (every order) | Total orders and net sales |
| Payment details | Nov 2024 – Nov 2026 (one row per payment) | Channel mix: in store, phone delivery, own online ordering, DoorDash |
| Guestbook | All guest profiles as of 2026-11-28 | First and last visit, visit count, lifetime spend, email status |
| Store's weekly sales ledger | Aug 2023 – Nov 2026 (every week since opening) | In-house, Uber Eats and DoorDash sales, including DoorDash before it was connected to Toast |

Code: `python -m src.retention.ingest` then `python -m src.retention.analyze` (queries in `sql/`). Names, card digits and card brand are never loaded; phone and email are stored only as salted hashes. Output: `data/processed/public_summary.json`.

## Findings

### 1. The store can identify about 1 in 4 of its orders

Known-guest visits are **26%** of all orders recorded in Toast (slightly high, since DoorDash orders before October 2025 weren't recorded; see Limits). A Toast guest profile exists only when an order carries a phone number or email: online orders and phone delivery do, walk-in pickup usually doesn't.

The orders the store *can* identify are its larger ones. A known guest's average visit is **1.8×** the average order. By channel (2026, average payment, in store = 1.0):

| Channel | Ticket index | Guest identified? |
|---|---:|---|
| Phone delivery | 3.8 | Yes (phone) |
| Own online ordering | 2.35 | Yes (phone and email) |
| DoorDash | 1.9 | No: DoorDash keeps the guest |
| In store / pickup | 1.0 | Usually not |

### 2. DoorDash grew, in-house sales didn't, and the store's own delivery moved to DoorDash

| Quarter | DoorDash | Walk-in / pickup | Online pickup | Phone delivery | Online delivery | In-house weekly sales (index) | New known guests per $ in-house (index) | per in-house order (index) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025 Q1 | 24% | 60% | – | 17% | – | 96 | 114 | 119 |
| 2025 Q2 | 20% | 64% | – | 16% | – | 107 | 95 | 100 |
| 2025 Q3 | 25% | 60% | – | 16% | – | 93 | 105 | 100 |
| 2025 Q4 | 21% | 62% | – | 17% | – | 106 | 83 | 67 |
| 2026 Q1 | 29% | 47% | 12% | 6% | 6% | 93 | 90 | 64 |
| 2026 Q2 | 30% | 44% | 16% | 5% | 5% | 98 | 84 | 60 |
| 2026 Q3 | 30% | 44% | 14% | 5% | 8% | 93 | 85 | 65 |

*Share of net sales by channel. DoorDash and in-house totals come from the store's own weekly sales ledger, which matches Toast week by week; in-house sales are split by channel in the same proportions as Toast payments. Indexes: average of 2025 Q2 and Q3 = 100. Toast online ordering launched in January 2026.*

- **Delivery apps have been 20–30% of sales since the store's first full quarter:** Uber Eats first, then DoorDash from December 2023. DoorDash ran on a separate tablet until it was connected to Toast in October 2025, so the ledger, not Toast, is the record before then.
- **DoorDash's share rose from about 22% in 2025 to about 30% in 2026.** Total weekly sales were about 5% higher in 2026 than in mid-2025, and that growth came through DoorDash. In-house weekly sales stayed flat (index 93–107).
- **Pickup held steady; online pickup replaced phoned-in pickup.** Walk-in plus online pickup stayed at about 58–64% of sales throughout. Online pickup reached about 14–16% as walk-in/pickup fell from about 60% to 44%, so it mostly moved existing pickup orders to a channel that identifies the guest.
- **Delivery moved to DoorDash.** The store's own delivery (phone plus online) fell from about 16–17% of sales in 2025 to 11–13% in 2026, while DoorDash rose from about 22% to 30%. Online delivery (5–8%) didn't make up for the drop in phone delivery (17% to 5%). That the same guests switched is likely but can't be confirmed from this data.
- **New identifiable guests per dollar of in-house sales fell about 15%** (index 85), even though online ordering captures email for about **80%** of new guests (up from about 65% in 2025). Counted per in-house order the drop looks like 35%, but that is mostly a jump in small tickets from October 2025, when the store started selling pizza by the slice (owner-reported; the timing matches): in-house payments rose about a third while in-house sales stayed flat. Per dollar is the fairer measure. Slice buyers are walk-ins, so they add transactions the store can't identify.

Taken together: more of the store's delivery business now goes through DoorDash, where it gains no guests and pays a 20–40% take, and the in-house side gains fewer new reachable guests per dollar than before.

### 3. Most identified guests order once, and a few carry the revenue

These figures cover only guests with a phone number or email on file, about 1 in 4 orders. A visit counts only when the order is tied to that profile, so a regular who orders online once and then walks in without giving a number shows as a one-visit guest. Repeat rates here are a floor, not the store's true repeat rate.

After merging 200 duplicate profiles that share a phone number:

- **70%** of identified guests have one visit; **30%** came back; **7%** have five or more.
- The top **10%** of identified guests account for **43%** of their spend, and the top **20%** for **58%**.
- Guests with five or more visits are 7% of identified guests and 30% of their spend.
- Repeat guests come back about every **109 days** on average, so Toast's default "lapsed after 30 days" overstates churn for a pizzeria. This report uses 180 days.

**The visit ladder: the first return is the hardest step.** A widely repeated restaurant rule of thumb says a first-time guest has about a 40% chance of a second visit, about 42% of a third, and over 70% of a fourth. It comes from Jon Taffer ([AskGaryVee, 2017](https://garyvaynerchuk.com/three-best-restaurant-tips-customer-retention/)), and no published study behind it could be found. This store's data tests it. Among identified guests first seen before June 2025, so everyone has had 18+ months to return (2,393 people, duplicates merged):

![Of 100 first-time guests, 40 come back for a second visit, 23 a third, 14 a fourth, 11 a fifth and 8 a sixth. The chance of returning rises from 40% to 56%, 62%, 76% and 72%.](../docs/visit_ladder.svg)

| Step | Rule of thumb (no published source) | This store (measured) |
|---|---:|---:|
| 1st visit → 2nd | ~40% | **40%** |
| 2nd → 3rd | ~42% | **56%** |
| 3rd → 4th | over 70% | **62%** |
| 4th → 5th | – | **76%** |
| 5th → 6th | – | **72%** |

The idea holds: each visit makes the next more likely, and the first return is the biggest drop. 60 of every 100 first-time guests never come back. The store's curve rises steadily rather than jumping at visit three. These rates count only visits tied to a phone number or email, so the true rates are, if anything, higher.

This is where the other findings meet. A second-visit offer sent after the first order is the obvious lever. It needs an email the store is allowed to use, and new opt-ins have been near zero since April 2026 (finding 5). The rule of thumb's own advice fits a pizzeria with a new slice program: make the incentive something free, not a discount.

### 4. A defined win-back list: lapsed regulars

**18%** of known guests are regulars (2+ visits) who haven't ordered in over 180 days. They account for **31%** of all known-guest spend. That makes a specific, reachable list for a win-back campaign, if the store can message them.

### 5. The store can email only 15% of its known guests

| Email status | Share of known guests |
|---|---:|
| Subscribed | 15% |
| Email on file, no opt-in recorded | 41% |
| Unsubscribed | 9% |
| No email | 35% |

None are subscribed to SMS.

**One checkout setting cut new email sign-ups to almost zero.** From October 2025, when head office began running email campaigns, new guests who gave an email opted in at a steady **75–85%** a week. In the week of **April 21, 2026** that fell to near **0%**, and it has stayed under 10% in every month since, while email capture held near 80%. The checkout opt-in box is now **unticked by default** (confirmed by the store), and a box that starts unticked gets few ticks without a reason to tick it. The likely change was from ticked to unticked by default. Canada's anti-spam law (CASL) doesn't accept a pre-ticked box as consent, so the switch may well have been deliberate.

The data rules out two other explanations:

- **Not a bulk import.** Sign-ups before the drop came in steadily (about 3 a day, never more than 13), and every subscribed profile has a real visit.
- **Not guests saying no.** Guests since the drop are mostly left with no preference recorded, not "unsubscribed", so they can still be asked for consent.

With an unticked box, the opt-in needs an incentive, such as a discount or a free item for joining, or a loyalty program where the email is the account.

### 6. DoorDash's cost, in context

Over the last 52 weeks DoorDash was **28%** of the store's sales (ledger; Toast payments give 27% for the last 12 months) and **20%** of payments. At the owner-reported take of 20% commission, up to about 40% with fees and marketing, DoorDash fees equal **6–11% of the store's total sales**. DoorDash's share has risen from about 22% in 2025 to about 30% in 2026.

For scale: on this store's average DoorDash order, the fees alone come to more than the whole three-visit program in the rule of thumb above, which Taffer costs at about $6 per guest for all three visits. DoorDash charges that on every order, and the guest stays DoorDash's.

## What this means for Owner.com

This store already has its own online ordering through Toast, so the opportunity here is **retention, not ordering**, the same pattern as the #1 prospect in [Project 1's report 03](https://github.com/mitchfett/local-business-prospect-scoring/blob/main/reports/03_deep_dive_uncle_fatihs.md). Mapped to Owner's listed products:

| Gap found | Owner product |
|---|---|
| 60% of first-time guests never return (the visit ladder) | Automated second-visit offers after a guest's first order |
| 41% of known guests have an email but no opt-in; since the box became unticked, new opt-ins are near 0% | AI-powered email marketing, with an opt-in incentive at checkout; loyalty sign-up |
| 18% of guests are lapsed regulars holding 31% of known-guest spend | Automated win-back campaigns; loyalty and rewards |
| DoorDash is 28% of sales and rising as the store's own delivery shrinks, at a 20–40% take, and keeps the guest | Branded app and direct ordering to move repeat DoorDash guests to an owned channel |
| 74% of orders are anonymous, mostly walk-in pickup | Loyalty sign-up at pickup, which turns anonymous orders into known guests |

**Caution:** this is one store. It shows what the data looks like and which questions to ask a prospect, not what every restaurant would see. SMS marketing is not yet available from Owner in Canada.

## Limits

- **No order-level guest history.** The Guestbook gives first visit, last visit and visit count, not each visit's date. Cohort repeat rates are right-censored, so newer cohorts look worse partly because they've had less time. Compare cohorts of similar age.
- **Spend definitions differ.** Toast's lifetime spend may include tax and tip; order totals are net sales. Ratios between the two are approximate.
- **Coverage changes over time.** The store has used DoorDash since December 2023, but its orders appear in Toast only from October 2025. The store's weekly ledger covers DoorDash sales before then (sales, not order counts), so channel shares use the ledger; the identified share of orders (finding 1) still uses Toast's order count and is slightly high before October 2025. Some 2025 walk-in pickups were rung up as "Dine In".
- **Slice sales change the order count.** From October 2025, when the store started selling by the slice, in-house payments rose about a third with no rise in in-house sales. That's why capture is measured per dollar as well as per order. Whether slices brought in new guests or replaced whole-pizza orders can't be told from this data.
- **Guest profiles depend on staff habits** (whether a phone number is taken at pickup), so capture rates partly measure process, not guests.
