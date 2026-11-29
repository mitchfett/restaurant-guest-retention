# Power BI dashboard: build guide

The CSVs in `exports/powerbi/` hold shares, ratios and indexes only, the same figures as `data/processed/public_summary.json`. There are no dollar figures and no guest rows. Rebuild them with:

```
python -m src.retention.export_bi
```

Keep the `.pbix` file local and put screenshots in `docs/`. **Never use "Publish to web"**: it makes the report public.

## Private dollar version (owner only)

```
python -m src.retention.export_bi --private   # -> data/raw/private_powerbi/weekly_sales_private.xlsx
```

This file holds weekly sales in dollars from the store's ledger, so it stays under `data/raw/`, which git ignores. Open it only in Power BI Desktop on your own computer. Don't upload it to a school or work account, and don't commit or share it.

- **Weekly sales vs target:** build a stacked area chart from the `weekly_sales_by_channel` sheet, with `week_start` on the X-axis, `sales` as the values and `channel` as the legend. Then add a line chart of `weekly_sales[weekly_target]`, or use the analytics pane's constant line at 9,900.
- **Weeks below target:** `COUNTROWS ( FILTER ( weekly_sales, weekly_sales[total] < weekly_sales[weekly_target] ) )`.

## 1. Load and model

1. Open Power BI Desktop (free on Windows) and choose **Get data → Excel workbook**. Pick `exports/powerbi/powerbi.xlsx`, tick every sheet in the Navigator, then click **Transform Data**. The CSVs hold the same tables for other tools; Power BI's Text/CSV option loads only one file at a time.
2. In Power Query, check the column types:
   - `quarter`, `channel`, `series`, `kpi` and `status` are Text.
   - `partial` is True/False.
   - The rest are Decimal or Whole number.
3. Set up the model:
   - Relate `dim_quarter[quarter]` one-to-many to the `quarter` column of each quarterly table: `sales_share_by_channel`, `payment_share_by_channel`, `weekly_sales_index`, `capture_index`, `new_guests_per_100_orders` and `cohorts`.
   - On `dim_quarter[label]`, use **Sort by column → sort**. Do the same for `channel` (by `channel_sort`), `visits` (by `visits_sort`) and `days_since_last_visit` (by `sort`).

## 2. Measures (DAX)

```DAX
Share % = SUM ( sales_share_by_channel[share_pct] ) / 100

DoorDash share % =
CALCULATE ( [Share %], sales_share_by_channel[channel] = "DoorDash" )

Own-channel share % = 1 - [DoorDash share %]
```

The quarter-on-quarter change steps back one quarter on `dim_quarter[sort]`, so it needs no date table:

```DAX
DoorDash share change (pts) =
VAR s = MAX ( dim_quarter[sort] )
VAR prevSort = IF ( MOD ( s, 10 ) = 1, s - 7, s - 1 )
VAR prev = CALCULATE ( [DoorDash share %], ALL ( dim_quarter ), dim_quarter[sort] = prevSort )
RETURN ( [DoorDash share %] - prev ) * 100

Never return % = 1 - LOOKUPVALUE ( visit_ladder[reach_per_100], visit_ladder[visit], 2 ) / 100

Complete quarters only = IF ( MAX ( sales_share_by_channel[partial] ), BLANK (), [Share %] )
```

## 3. Pages

| Page | Question it answers | Visuals |
|---|---|---|
| **1. Overview** | What are the three numbers an owner should act on? | Cards from `kpis`: 60% never return, DoorDash 28% of sales, lapsed regulars 31% of guest spend. One line of text under each card on what to do. |
| **2. Where sales come from** | Is delivery moving off our own channels? | 100% stacked column of `sales_share_by_channel` by `dim_quarter[label]`, legend `channel`. Line of `weekly_sales_index` (in-house vs total). Slicer: complete quarters only (`partial` = False). |
| **3. Guest capture** | Are we still collecting new guests as the mix shifts? | Line of `capture_index` (2 series, base 2025Q2–Q3 = 100) with a constant line at 100. Column of `new_guests_per_100_orders`. |
| **4. The visit ladder** | Where do guests drop off? | Column of `visit_ladder[reach_per_100]` by visit, line of `rule_of_thumb_pct`. Table of return rates. Bar of `visit_distribution`, guests vs spend. |
| **5. Reach and win-back** | Can we contact the guests worth winning back? | Donut or bar of `email_reach`. Bar of `recency`. Line of `cohorts[email_share_pct]` and `subscribed_share_pct` by quarter, which shows the 2026Q2 opt-in drop. |

## 4. Design rules

- Use the same channel colours as the repo's SVG charts:

  | Channel | Colour |
  |---|---|
  | In store | `#257de0` |
  | Phone delivery | `#f2a600` |
  | Online pickup | `#00b894` |
  | Online delivery | `#6a4ce2` |
  | DoorDash | `#f47230` |

- Use one y-axis per visual; never a secondary axis.
- Mark partial quarters, or filter them out with the `partial` column.
- Title each visual with its takeaway (for example "DoorDash went from 20% to 30% of sales"), not just the metric name.
