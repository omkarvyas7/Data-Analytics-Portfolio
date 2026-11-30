# Executive summary: Are Action movies more successful for Disney?

**To:** Studio leadership, green-light committee  
**From:** Business analytics  
**Scope:** 153 Disney releases, 1982-2016, with budget and star power data. Gross is domestic, inflation-adjusted.

## Bottom line
Action films earn more at the box office mainly because Disney spends more on them. At comparable budget, quality and star power, Action adds no detectable premium (+0.2%, p = 0.98), though the interval is wide (-21% to +28%). Green-light decisions should rest on budget-adjusted expected return and quality, not on genre.

## Findings
1. Without controls, Action films do gross more: $206M vs $117M on average (+76%). A Welch t-test gives p = 0.037 and a rank test p = 0.021. The gap depends on the sample: on the larger 353-film sample, which doesn't need star power, it is $148M vs $108M and not significant (p = 0.12).
2. Most of that gap is budget. Action films cost 1.86x as much. With budget, IMDb score and star power held constant, the Action effect is +0.2% (95% CI -21% to +28%, p = 0.98). That is not statistically significant, and the interval is wide, so a modest effect either way can't be ruled out. The larger 353-film sample, with no star power in the model, gives +11% (CI -11% to +38%, p = 0.36).
3. Budget and quality are what move gross. A 1% bigger budget goes with about 0.85% more gross (95% CI 0.62 to 1.07). The interval includes 1, so the data don't show diminishing returns to budget. One extra IMDb point goes with +47% gross (p = 0.0010). Star power shows no effect (p = 0.49). The model has R-squared 0.40 on n = 153 films.
4. Return per budget dollar doesn't separate the groups clearly. Mean ROI is 1.23x for Action vs 1.89x for other films (Welch p = 0.004), but a few non-Action hits pull that mean up. Median ROI is 1.29x vs 1.21x, pooled ROI is 1.41x vs 1.49x, and a rank test gives p = 0.57.
5. Marvel is the outlier. Its 7 films are 4.6% of the sample but earn 14.1% of sample revenue, at a pooled 1.89x ROI. Without Marvel, the Action effect is -7.7% (p = 0.56). In the top budget third, Action films average $287M vs $195M for other films, but 5 of those 13 Action films are Marvel. Without them the Action average is $189M.

![Action premium by model](../screenshots/chart_action_effect.png)

## Key numbers

| Metric | Action | Non-Action |
|---|---|---|
| Films | 20 | 133 |
| Average adj. gross | $206M | $117M |
| Average adj. budget | $146M | $78M |
| Mean ROI (gross/budget) | 1.23x | 1.89x |
| Median ROI | 1.29x | 1.21x |

## Recommendation for green-lighting decisions
- Don't use genre alone as a green-light criterion. Judge each project on budget-adjusted expected return and quality. The what-if sheet in excel/Disney_Genre_Performance.xlsx works as a first-pass screen, not a forecast.
- Put quality ahead of spend. In the model, +0.5 IMDb points is worth about +21% gross. Doubling the budget adds about 80% (elasticity 0.85, interval 0.62 to 1.07).
- Treat Marvel-type franchises as a separate portfolio. They are not evidence that Action works: non-Marvel Action returned 1.05x per budget dollar vs 1.49x for other genres.
- Worked example from the What_If sheet: a $150M film with a 6.8 IMDb score and star power 800 is expected to gross $248.8M as non-Action and $249.4M as Action, a difference of $0.6M. Allowing for the Action interval, the Action figure could sit anywhere from $196M to $318M. Raising the expected score to 7.3 lifts the Action figure to $302M.

## Method
Disney's gross file (579 titles) was joined to a public movies file on title. 457 titles matched. 30 of those matched a different film (usually a later remake, with a release year more than one year apart) and were rejected. 353 of the rest have a budget, and 153 also have a lead star on the 500-actor popularity list. A Welch t-test compared Action and non-Action gross. An OLS regression of log gross on Action, log budget, star power and IMDb score, with HC3 standard errors, separated the genre effect from budget. The model was re-run without Marvel, with IMDb's genre label, with Action interactions, and on the larger sample without star power.

## Limitations
- Small sample. 153 films, only 20 labelled Action, so the Action interval is wide.
- Selection. 353 Disney titles have a correct budget match, but the model also needs star power, which exists only for the 500 actors in the popularity file. That leaves 153 films. A check on the larger 353-film sample (no star power) points the same way.
- Star power is the `rating` number in Actors_Raw.txt for each film's first-billed star. I don't know that list's scale or date. It's a present-day popularity snapshot applied to films from the 1980s on, it scores the voice lead in animated films, and it covers only 500 actors, so its range is narrow. "No effect" means no effect within that range.
- The data is observational. Budgets are set with expected demand in mind, so the model shows association, not causation.
- Gross is domestic only (Disney's gross file), and budgets exclude marketing. movies.csv has a worldwide gross column that this analysis does not use. Streaming and merchandise revenue are not counted.
- Disney and IMDb label genres differently (20 vs 43 Action films). The result holds under both labels.

## Next steps
- Re-run the model on worldwide gross (the gross column in movies.csv) as a check on the domestic-only result.
- Add marketing spend if it can be sourced.
- Re-run as new releases close their theatrical window.
- Pilot the What_If screen on the next three green-light submissions and compare with actuals.
