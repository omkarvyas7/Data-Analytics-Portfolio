# Ride-Hailing Dispatch: First-Dispatch vs Batched Matching

Most ride-hailing apps started out sending each request to the nearest open driver, one at a time. I wanted to see how much rider wait time, unmatched demand and contribution that habit gives up compared with matching a short batch of requests all at once, and what an operations team would actually change.

Built with SQL (SQLite), Excel (SUMIFS / AVERAGEIFS / INDEX-MATCH what-if model), a CSV extract and build spec for a Tableau or QuickSight dashboard (not built), Python (numpy, pandas, scipy, cvxpy) and a short memo plus requirements doc in Word / PDF.

![Dispatch Performance Dashboard design preview](screenshots/dashboard.png)

*Design preview: a matplotlib render of the layout in dashboard/dashboard_spec.md, drawn from dashboard/tableau_extract.csv. No BI workbook is included.*

> All data is synthetic, generated with a fixed numpy seed (42). None of it comes from Uber or any other company, and this wasn't done at or for Uber. Uber is only the public example of the dispatch problem.

## What I found

I ran 1,000 simulated batching windows (14,795 rider requests) and put every protocol through the same riders and drivers.

- Batching cuts average rider ETA from 6.49 to 4.95 minutes (-23.69%). The average window p90 drops from 11.72 to 7.91 minutes (-32.53%). Match rate stays at 85.56%, same as greedy.
- The long-wait tail mostly goes away. Riders waiting 12+ minutes fall from 10.49% to 2.05% of matched riders, and drivers spend 62.66 unpaid en-route minutes per window instead of 82.12.
- Add a maximum dispatch radius and greedy starts stranding riders it could have served. Batching lifts match rate from 73.33% to 77.31% (+3.98 pp), lowers average ETA by 6.72% and adds 5.96% modelled contribution ($7.27 per window, $7,269 over 1,000 windows). These are averages over windows whose radius is drawn at random from 1.5, 2, 3 and 4 miles, not the effect of one radius. In the 270 windows drawn at 3 miles: match rate 79.71% (greedy) vs 84.54% (batched), +4.83 pp; contribution $127.78 vs $136.58 per window (+6.89%).
- The gain is biggest when drivers are scarce: 43.06% lower ETA in under-supplied windows (fewer than 0.8 drivers per rider) against 9.60% in over-supplied ones.
- A naive dashboard would flag 506 windows where batching looks worse on some KPI. The count of true ETA regressions on the same riders is 0, but the assignment guarantees that (batched min-ETA minimises total ETA among maximum-size matchings), so it is not a finding. 255 windows have a higher average ETA, consistent with batching serving extra riders, 85 only have a longer p90 tail, and 166 earn less contribution because the objective ignores fare.

## What I'd recommend

Switch from greedy first-dispatch to batched min-ETA assignment with a 3-mile maximum dispatch radius. Roll it out as a proposed zone-level switch-back pilot, tracked on a planned Dispatch Performance Dashboard (spec and design preview only, not built).

- Expected effect in the simulation: -23.69% average ETA and -32.53% p90 ETA at the same match rate (no radius). With a radius on, the 3-mile windows alone show +4.83 pp match rate (79.71% greedy, 84.54% batched) and +6.89% contribution per window ($127.78 vs $136.58). The +3.98 pp and +5.96% figures above average over a random mix of 1.5, 2, 3 and 4 mile windows.
- 3 miles is a design choice, not an optimum. Batching keeps an 84.54% match rate there against 86.35% with no radius (a 1.81 pp cost), at 4.89 vs 4.95 minutes average ETA. At 1.5 miles match rate falls to 64.25%. Each radius row in `sql/04` uses a different set of windows (246, 231, 270 and 253 windows, because the radius is drawn per window), so differences between radius rows mix window effects with radius effects and 3 and 4 miles cannot be ranked.
- A contribution-maximizing objective adds 12.01% contribution over greedy, but average ETA rises 3.66% versus greedy (radius enforced). I'd hold that for later.
- The full memo is in [docs/Executive_Summary_Dispatch_Recommendation.md](docs/Executive_Summary_Dispatch_Recommendation.md), with `.docx` and `.pdf` copies.

## How I approached it

I framed it loosely as DMAIC.

- Define: the gap in first-dispatch is the long-wait tail, stranded riders and deadhead time. KPI definitions are in the [requirements doc](docs/Requirements_Dispatch_Performance_Dashboard.md).
- Measure: `src/simulate.py` runs 1,000 seeded windows (6 x 6 mile zone, about 15 requests each, 0.6 to 1.5 drivers per rider, 1.5 to 4 mile radius). It records avg and p90 ETA, total en-route time, match rate, unmatched riders, share of drivers matched and contribution for five protocols.
- Analyze: seven SQL queries in `sql/` cover the scorecard, % change vs greedy, ETA bands, radius and supply sensitivity (CASE, CTEs, LAG / RANK) and a gap list that sorts flagged windows by cause.
- Improve: batched assignment uses `scipy.optimize.linear_sum_assignment`. I checked it against a cvxpy integer program with the same objective as the notebook's (written for the check, not the notebook's own models) on 25 windows and got the same optima (`src/validate_ilp.py`).
- Control: the dashboard spec has metric definitions, filters and a planned daily refresh, and the gap classification keeps a pilot from being stopped on a false alarm.

The original notebook is in [notebooks/Uber_dispatch_optimization.ipynb](notebooks/Uber_dispatch_optimization.ipynb). It has four models: first-dispatch picking the minimum-ETA driver within a max radius, batched dispatch minimizing total ETA, batched dispatch maximizing profit within the radius, and push-notification time-slot scheduling that maximizes a predicted-response score under per-slot and total caps. Its results are unchanged (batch ETA 0.1015, batch profit 1322.7378, notification score 239.58). The ETA values are placeholders (see assumptions), and the profit noise is one random draw per driver column, with profit rising with distance.

## What's in the repo

| Piece | Where |
|---|---|
| SQL analysis | `sql/01` to `07`, run by `src/run_sql.py`. Outputs land in `data/processed/sql_*.csv` |
| Excel model | `excel/Dispatch_KPI_Model.xlsx`: Results table, Summary (COUNTIFS / SUMIFS / AVERAGEIFS), Sensitivity grids, Grid lookup, WhatIf inputs with data validation and INDEX/MATCH, conditional formatting, 5 native charts |
| Dashboard (design only, not built) | `dashboard/tableau_extract.csv` (CSV extract), `dashboard/dashboard_spec.md` (build spec), `screenshots/dashboard.png` (design preview) |
| Requirements doc | `docs/Requirements_Dispatch_Performance_Dashboard.md` / `.docx` (goals, RACI, testable FRs, metric definitions, risks, timeline) |
| Recommendation memo | `docs/Executive_Summary_Dispatch_Recommendation.md` / `.docx` / `.pdf`, including the proposed pilot plan and go / no-go criteria |
| Simulation and checks | `src/simulate.py` (Monte Carlo), `src/validate_ilp.py` (ILP cross-check) |
| Original models | Integer programs in the notebook |

## Layout

```
Optimizing-Ride-Hailing-Services-Uber/
  README.md  LICENSE  requirements.txt  .gitignore
  data/raw/dispatch_windows.csv            simulated window inputs (demand, supply, radius)
  data/processed/                          simulation_results.csv, simulation_matches.csv, sql_*.csv, key_metrics.json
  sql/                                     01_kpi_by_protocol ... 07_gap_summary_by_segment
  src/                                     simulate, build_db, run_sql, validate_ilp, make_excel,
                                           make_dashboard, metrics, make_docs, run_notebook, run_all
  notebooks/Uber_dispatch_optimization.ipynb   original cvxpy integer programs (executed)
  excel/Dispatch_KPI_Model.xlsx
  dashboard/                               tableau_extract.csv, tableau_eta_distribution.csv, dashboard_spec.md
  docs/                                    executive summary (md, docx, pdf), requirements (md, docx)
  screenshots/                             dashboard.png + 4 charts
```

## Running it

```
git clone https://github.com/omkarvyas7/Data-Analytics-Portfolio.git
cd Data-Analytics-Portfolio/Optimizing-Ride-Hailing-Services-Uber
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/run_all.py
```

`run_all.py` rebuilds the simulation, the SQLite database (`data/processed/dispatch_sim.db`, git-ignored), SQL outputs, Excel model, dashboard extract and PNGs, and the docs, then re-runs the notebook. Without cvxpy it skips the ILP cross-check and the notebook run and keeps the notebook's saved outputs. Excel formulas calculate when you open the workbook. The WhatIf tab shows how many simulated windows sit behind the selected scenario, and its per-day dollar figure multiplies by an invented 10,000 windows a day, so it is illustrative only.

## Data and assumptions

- All data is synthetic (made by `src/simulate.py`, seed 42). None of it comes from Uber or any employer. Each window is a 6 x 6 mile zone with Manhattan distances, 18 mph average speed, lognormal traffic noise and a 1-minute pickup overhead.
- Contribution is fare ($2.50 base + $1.25 per trip mile + $0.30 per trip minute) minus $0.65 per unpaid en-route mile. It's a modelling assumption, not a financial figure.
- Trip length is lognormal with a median of 4 miles, and each trip takes 2.5 minutes per trip mile (24 mph), while en-route speed to the pickup is 18 mph.
- Batching holds requests for a window (about 30 seconds in the design). Rider ETA counts only driver arrival time and excludes that wait, so the ETA savings are not shown net of the hold. Both protocols see exact ETAs, and greedy takes riders in random order.
- All figures are for one seed (42). There are no confidence intervals or repeat seeds, and the radius and supply rows rest on a few hundred windows each.
- The Excel Sensitivity tab groups windows by design supply ratio (the ratio each window was built with). The SQL, dashboard and numbers in this README group by realised drivers per rider, so the two supply tables differ.
- Unmatched riders don't carry into the next window, and I didn't model cancellations or driver repositioning. You'd want a field pilot before planning off these numbers.
- The notebook's ETA draw (`rng.pareto(distance)`) is left as I first wrote it. It makes ETA fall as distance grows, so the notebook's printed ETA values (0.1015, 0.0542) have no physical meaning. The fleet simulation uses distance over speed instead.
- The SQL targets SQLite 3.45 with ANSI-style CTEs and window functions, and should run on Postgres or Redshift with little or no change.
