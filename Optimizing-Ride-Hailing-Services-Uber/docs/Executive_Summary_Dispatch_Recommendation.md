# Executive Summary: Moving from First-Dispatch to Batched Dispatch

For: Rider Operations leadership, Marketplace Program Manager, Finance partner, Dispatch engineering lead
Basis: Monte Carlo simulation of 1,000 seeded batching windows (14,795 rider requests). All data is synthetic. None of it comes from Uber or any employer.

## Recommendation

Replace greedy first-dispatch with batched assignment that minimizes total rider ETA, cap the dispatch radius at 3 miles, and roll the change out through a proposed zone-level pilot, tracked on a planned Dispatch Performance Dashboard (a design spec and preview exist; the dashboard is not built). In the simulation this cuts average rider ETA by 23.7% with no change in match rate. The 3-mile radius is a design choice, not a tested optimum. At 3 miles (the 270 windows drawn with that radius) batching serves 84.54% of riders against 79.71% for greedy (+4.83 pp), average ETA is 4.89 against 5.12 minutes, and modelled contribution is $136.58 against $127.78 per window (+6.89%). All figures are for one seed (42) with no confidence intervals.

## The problem with first-dispatch

- Greedy first-dispatch gives each request the nearest open driver in arrival order. Early requests take drivers that later requests needed, and the tail grows: 10.49% of matched riders wait 12+ minutes, and the average window p90 ETA is 11.72 minutes.
- On the same riders and drivers, greedy dispatch costs 82.12 unpaid en-route minutes per window. Batching costs 62.66.
- Once a dispatch radius is enforced, greedy dispatch strands riders it could have served. Averaged over windows whose radius is drawn at random from 1.5, 2, 3 and 4 miles, its match rate is 73.33%, against 77.31% for batching.

## Results

| KPI | Greedy first-dispatch | Batched min-ETA | Change |
|---|---|---|---|
| Avg rider ETA (min), no radius | 6.49 | 4.95 | -23.69% |
| Avg window p90 ETA (min), no radius | 11.72 | 7.91 | -32.53% |
| Riders waiting 12+ min, no radius | 10.49% | 2.05% | -8.44 pp |
| Match rate, average over random 1.5, 2, 3 or 4 mile radius | 73.33% | 77.31% | +3.98 pp |
| Avg rider ETA (min), same radius mix | 4.85 | 4.52 | -6.72% |
| Contribution per window, same radius mix | $122.01 | $129.28 | +5.96% |
| Match rate, 3-mile windows only (270 windows) | 79.71% | 84.54% | +4.83 pp |
| Contribution per window, 3-mile windows only | $127.78 | $136.58 | +6.89% |

- The gain is largest when drivers are scarce. In under-supplied windows (fewer than 0.8 drivers per rider, 310 windows) batching cuts ETA by 43.06% (3.81 minutes per rider). In over-supplied windows (360 windows) the gain is 9.60% (0.47 minutes).
- The radius is the main trade-off. At 3 miles batching has an 84.54% match rate against 86.35% with no radius (a cost of 1.81 pp), at 4.89 against 4.95 minutes average ETA. At 1.5 miles the match rate falls to 64.25%. Each radius row uses a different set of windows (the radius is drawn per window), so differences between radius rows mix window effects with radius effects and 3 and 4 miles cannot be ranked.
- Maximizing contribution instead of minimizing ETA adds 12.01% contribution over greedy (radius enforced), but average ETA rises 3.66% versus greedy. That is why it is not the default.

## Risks and how the planned dashboard would catch them

The gap analysis flags 506 of 1,000 windows where batching looks worse on at least one KPI. The count of true ETA regressions on the same riders is 0, but that is guaranteed by the assignment, not a finding: batched min-ETA minimises total ETA among maximum-size matchings, so with equal matches its average ETA cannot exceed greedy's. In 255 windows average ETA is higher, which is consistent with batching serving extra riders who would otherwise go unmatched. 85 have a longer p90 tail with a better average, and 166 earn less contribution because the objective ignores fare. The planned dashboard would label each flag by cause, so operations could tell these apart from a real regression before deciding to roll back.

## Proposed plan (planned, not started)

The weeks below match the milestone table in the requirements doc. None of these steps has happened.

1. Weeks 1-2: agree requirements, KPI definitions and guardrails (avg ETA, p90 ETA, match rate, unmatched riders, share of drivers matched, contribution) with Finance and Dispatch engineering.
2. Weeks 3-4: build the Dispatch Performance Dashboard on the simulated extract and test it with operations leads.
3. Weeks 5-8: switch-back pilot in a set of zones, comparing batched min-ETA with a 3-mile radius against current first-dispatch. Review the dashboard daily.
4. Week 9: go or no-go. Go if p90 ETA improves, match rate does not drop, and no zone shows a true regression for 3 consecutive days.
5. After a go decision: test a contribution-weighted objective, but only in zones where ETA is already within target.

## Assumptions and limits

- 6 x 6 mile zone, 18 mph average speed, lognormal traffic noise, about 15 requests per window, design supply ratios of 0.6 to 1.5 drivers per rider, radius drawn from 1.5, 2, 3 and 4 miles.
- Contribution is fare (base $2.50 + $1.25 per trip mile + $0.30 per trip minute) minus $0.65 per unpaid en-route mile. It is a model input, not a P&L figure.
- Trip length is lognormal with a median of 4 miles, trip time is 2.5 minutes per trip mile, and en-route speed is 18 mph.
- Batching holds requests for a window (think 30 seconds). Rider ETA counts only driver arrival time and excludes that wait, so the ETA saving is not shown net of the hold.
- Both protocols see exact ETAs, and greedy takes riders in random order.
- All figures are for one seed (42), with no confidence intervals or repeat seeds. Radius rows rest on about 230 to 270 windows each.
- Unmatched riders do not carry into the next window, and driver repositioning and cancellations are not modelled. These figures need a field pilot before they are used for planning.
