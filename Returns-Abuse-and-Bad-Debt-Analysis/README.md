# Returns Abuse and Bad Debt Analysis

I wanted to know which return behaviors actually cost an e-commerce returns program money, and whether those losses can be cut without making things worse for the customers who aren't doing anything wrong. Instant refunds were the obvious suspect. They are part of the story, but it turns out a small group of customers matters more than the refund type.

Built with SQL (SQLite, CTEs, window functions), Python (pandas, statsmodels, scipy, matplotlib) and Excel (SUMIFS, COUNTIFS, XLOOKUP, INDEX/MATCH, a what-if sheet). There's also a CSV extract and build spec for a Tableau or QuickSight dashboard (not built), and a few Word/PDF write-ups.

![Returns Risk & Bad Debt Dashboard design preview](screenshots/dashboard.png)

*Design preview: a matplotlib render of the layout in dashboard/dashboard_spec.md, drawn from dashboard/tableau_extract.csv. No BI workbook is included.*

## What I found
- Bad debt lands mostly on instant refunds. It came to $80,032 (2.77% of refund dollars), where bad debt means refund issued, item not back within 30 days. Items that arrive after day 30 still count. 73% of that was instant refunds, which go bad at 3.61% compared with 1.69% for standard ones.
- High-risk customers are 2.7% of active customers and 31.3% of loss dollars in the held-out months. 59.1% of them had a loss event, against 6.3% in the Low tier (9.4x, chi-square p < 0.001; score AUC 0.67).
- The biggest patterns over 24 months were Serial returners (resale value lost, not fraud) at $182,119, Wardrobing (used high-value item, fast return) at $90,984, and Bad debt (refund issued, item not back within 30 days) at $80,032. The serial returner figure is a cost-to-serve estimate (refund minus resale value on ordinary returns), not a loss. The patterns overlap, so don't add them up.
- The reason code often doesn't match what shows up at the warehouse. 12.8% of graded "no longer needed" returns were used, damaged, empty or the wrong item. In the logistic regression, an address with clustered INR claims multiplies the odds of a future loss by 11.2x, and a past condition mismatch by 3.6x.
- For context, the return rate is 15.4% overall and 31.8% for Apparel. November and December orders come back at 17.8%, compared with 14.5% the rest of the year.

## What I'd change
Ending instant refunds for everyone is the blunt option. It saves $37,629 but slows refunds for 23.5% of good customers. A targeted package saves less and touches far fewer people: refund-on-receipt for the High tier, a 15% restocking fee on repeat "no longer needed" returns, and an investigation step for INR claims from flagged addresses. Replayed on July to December 2025, it would have saved **$23,453** (15.2% of loss dollars) and touched 1.18% of good customers. The full trade-off table is in the [policy memo](docs/Policy_Recommendation_Memo.md).

## How I worked through it
I loosely followed DMAIC.

1. Define: wrote down the question, metrics and requirements in the [BRD](docs/BRD_Returns_Risk_Dashboard.md).
2. Measure: data-quality checks and cleaning (sql/01-02), then baselines for return rate, cycle time and bad debt (sql/03-06).
3. Analyze: built customer features with 90-day rolling windows (sql/07) and turned them into a points score and tiers (sql/08). Looked at abuse patterns and signup cohorts (sql/12, sql/10), then tested the tiers on months the score never saw (src/stats_analysis.py).
4. Improve: replayed seven policy scenarios and compared $ saved with good customers affected (sql/11). The Excel workbook lets you change the thresholds and watch the numbers move.
5. Control: a dashboard design spec with a planned refresh schedule and a data-quality panel (the dashboard itself is not built), a sample weekly status note, and a proposed pilot plan with guardrails.

## What's in the repo
| Piece | Where |
|---|---|
| 12 numbered SQL queries: data quality, return rate, cycle time, bad debt, window-function features, risk tiers, cohorts, policy simulation | [sql/](sql) |
| Statistical checks: chi-square, two-proportion z-tests, logistic regression with odds ratios | [src/stats_analysis.py](src/stats_analysis.py) |
| Notebook that walks through the analysis | [notebooks/analysis.ipynb](notebooks/analysis.ipynb) |
| Excel what-if model (Policy What-If, Summary, Monthly, Tier Lookup tabs) | [excel/Returns_Risk_Model.xlsx](excel/Returns_Risk_Model.xlsx) |
| CSV extract and build spec for a Tableau or QuickSight dashboard (not built), plus a design preview render | [dashboard/](dashboard), [screenshots/dashboard.png](screenshots/dashboard.png) |
| Requirements doc with goals, RACI, testable requirements and metric definitions | [docs/BRD_Returns_Risk_Dashboard.md](docs/BRD_Returns_Risk_Dashboard.md) (+ .docx) |
| Policy memo and a sample weekly status note | [docs/Policy_Recommendation_Memo.md](docs/Policy_Recommendation_Memo.md) (+ .docx, .pdf), [docs/Stakeholder_Status_Update.md](docs/Stakeholder_Status_Update.md) |
| Condition grading and resale recovery by reason code | sql/04 |
| Raw synthetic CSVs, query outputs and metrics.json | data/raw/, data/processed/ |
| One-command rebuild | src/run_all.py |

## How to run
```
git clone https://github.com/omkarvyas7/Data-Analytics-Portfolio.git
cd Data-Analytics-Portfolio/Returns-Abuse-and-Bad-Debt-Analysis
python -m venv .venv
.venv\Scripts\activate
# macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/run_all.py
```
Needs Python 3.10+ (tested on 3.13). `run_all.py` rebuilds everything from scratch: the data, the SQLite database, every query, the stats, the Excel workbook, the charts, the docs, and the executed notebook. It takes about a minute. The ~90 MB database is deleted at the end. Run `python src/run_all.py --keep-db` if you want `data/returns.db` around for your own queries or to rerun the notebook. The workbook is written without calculated values, so open it in Excel and save it once before viewing it anywhere else.

The SQL targets SQLite 3.45 (CTEs, window functions with RANGE frames). Date math uses `julianday()` and `substr()`. In Redshift or Postgres those become `DATEDIFF` / `DATE_TRUNC`.

## About the data
All data is synthetic (made by src/generate_data.py). None of it comes from Amazon or any employer. The generator uses a fixed seed and creates 20,000 customers and 251,075 clean orders over 24 months, with a Q4 peak. Most customers behave normally. Mixed in are serial returners, wardrobers, empty-box and wrong-item returns, INR claims clustered by address, and instant refunds where the item never ships back. I also added some dirty records on purpose (duplicates, null reason codes, negative prices) so sql/01-02 has something to clean. data/raw/carrier_scans.csv is generated for completeness; no query uses it.

Two figures look alike but are different sets of refunds. Bad debt (refund issued, item not back within 30 days) is $80,032 on physical returns. INR concessions (customer says item not delivered) are $80,163 on paid INR claims, which are never counted as bad debt.

## Assumptions and limits
- The 70% denial rate for INR claims from flagged addresses (S6) is an assumption with no source. S6 shows 0 good customers affected by construction: anyone with an INR claim is not a good customer, and a wrongly denied genuine claim costs nothing in the model.
- Resale recovery rates by condition (new 90%, open-box 70%, used 35%, damaged 10%, wrong item 5%, empty box 0%) are assumed, not measured.
- A "good customer" is an active customer with no realised loss event in the replay window. Harm to customers who would have had a loss later is not counted, and the cost of a slower refund is not priced.
- Savings assume no change in customer behavior, count the 15% restocking fee as fully saved, cover one 6-month window (July to December 2025) that includes the Q4 peak, and leave out implementation cost.
- Tier validation runs on synthetic data where each customer keeps one behavior segment for all 24 months, and the score inputs (INR claims, condition mismatches, refunds with no item back) overlap the loss-event definition. Read the 9.4x lift (AUC 0.67) as an upper bound on how well the score would work on real data.
- Point weights are judgment calls, not fitted to the data.
- The 15% loss-reduction goal (BRD G4) was fitted to what the recommended package achieves (15.2%), so it is a design target, not an independent test.

License: MIT
