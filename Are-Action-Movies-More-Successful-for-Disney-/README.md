# Are Action Movies More Successful for Disney?

Action films seem to dominate Disney's box office, so should the studio favour them when deciding what to green-light?

Short answer: no. Action films do gross more on average, but they also get much bigger budgets. Once budget is controlled, the Action effect is not statistically significant (p = 0.98), though the interval is wide (-21% to +28%).

Built with SQL (SQLite, window functions), Excel (COUNTIFS/AVERAGEIFS/SUMIFS, XLOOKUP, INDEX/MATCH, a what-if model), a CSV extract and layout spec for a dashboard, Python (pandas, SciPy, statsmodels, matplotlib) and a short Word/PDF memo.

![Dashboard preview](screenshots/dashboard.png)

*A mock-up. It is a matplotlib render of the layout in `dashboard/dashboard_spec.md`, drawn from `dashboard/tableau_extract.csv`. No Tableau workbook is included.*

## What I found

- Without controls, Action films do gross more: $206M vs $117M on average (+76%). A Welch t-test gives p = 0.037 and a rank test p = 0.021. The gap depends on the sample: on the larger 353-film sample, which doesn't need star power, it is $148M vs $108M and not significant (p = 0.12).
- Most of that gap is budget. Action films cost 1.86x as much. With budget, IMDb score and star power held constant, the Action effect is +0.2% (95% CI -21% to +28%, p = 0.98). That is not statistically significant, and the interval is wide, so a modest effect either way can't be ruled out. The larger 353-film sample, with no star power in the model, gives +11% (CI -11% to +38%, p = 0.36).
- Budget and quality are what move gross. A 1% bigger budget goes with about 0.85% more gross (95% CI 0.62 to 1.07). The interval includes 1, so the data don't show diminishing returns to budget. One extra IMDb point goes with +47% gross (p = 0.0010). Star power shows no effect (p = 0.49). The model has R-squared 0.40 on n = 153 films.
- Return per budget dollar doesn't separate the groups clearly. Mean ROI is 1.23x for Action vs 1.89x for other films (Welch p = 0.004), but a few non-Action hits pull that mean up. Median ROI is 1.29x vs 1.21x, pooled ROI is 1.41x vs 1.49x, and a rank test gives p = 0.57.
- Marvel is the outlier. Its 7 films are 4.6% of the sample but earn 14.1% of sample revenue, at a pooled 1.89x ROI. Without Marvel, the Action effect is -7.7% (p = 0.56). In the top budget third, Action films average $287M vs $195M for other films, but 5 of those 13 Action films are Marvel. Without them the Action average is $189M.

![Action premium by model](screenshots/chart_action_effect.png)

## What I'd recommend

- Don't use genre alone as a green-light criterion. Judge each project on budget-adjusted expected return and quality. The what-if sheet in excel/Disney_Genre_Performance.xlsx works as a first-pass screen, not a forecast.
- Put quality ahead of spend. In the model, +0.5 IMDb points is worth about +21% gross. Doubling the budget adds about 80% (elasticity 0.85, interval 0.62 to 1.07).
- Treat Marvel-type franchises as a separate portfolio. They are not evidence that Action works: non-Marvel Action returned 1.05x per budget dollar vs 1.49x for other genres.
- Worked example from the What_If sheet: a $150M film with a 6.8 IMDb score and star power 800 is expected to gross $248.8M as non-Action and $249.4M as Action, a difference of $0.6M. Allowing for the Action interval, the Action figure could sit anywhere from $196M to $318M. Raising the expected score to 7.3 lifts the Action figure to $302M.

The memo version for leadership is [docs/Executive_Summary.md](docs/Executive_Summary.md) (also as .docx and .pdf).

## How I got there

`src/build_merge.py` builds the film table from the three raw files. Disney's gross file (579 titles) is joined to a public movies file on title. 457 titles match, but 30 of those matched a different film with the same name (the 1991 Beauty and the Beast got the 2017 remake's budget, for example), so a match counts only if the two release years are within one year. 353 films have a budget. The model also needs star power, which exists only for the 500 actors in the popularity file, and that leaves 153 films. Every step and its row count is in `data/processed/merge_log.csv`.

From there I ran SQL for profiling and the genre and ROI cuts, a Welch t-test on raw gross, and an OLS model of log gross on Action, log budget, star power and IMDb score with HC3 standard errors. To see if the answer moved, I re-ran it without Marvel, with IMDb's genre label instead of Disney's, with Action interactions, and on the larger sample without star power. The Action effect stayed non-significant each time.

| | |
|---|---|
| ![Gross by genre](screenshots/chart_gross_by_genre.png) | ![Budget vs gross](screenshots/chart_budget_vs_gross.png) |

## What's in the repo

| Piece | Where |
|---|---|
| Raw sources: Disney gross, movies.csv, Actors_Raw.txt | `data/raw/` |
| The merge built from them, with a row count after every rule | `src/build_merge.py`, `data/processed/merged_films.csv`, `merge_log.csv` |
| Eight SQL queries: quality checks, genre/decade revenue, ROI, rankings, star power, Marvel, budget bands | `sql/01`-`08`, results in `data/processed/sql_outputs/` |
| Cleaning steps and row counts | `src/common.py`, `data/processed/cleaning_log.csv` |
| Excel workbook with genre KPIs, a title lookup and a what-if sheet, all live formulas | `excel/Disney_Genre_Performance.xlsx` |
| Dashboard extract and layout spec | `dashboard/tableau_extract.csv`, `dashboard/dashboard_spec.md` |
| Statistics (t-tests, regressions) | `notebooks/Disney_analysis_v2.ipynb` (executed), `src/analysis.py` |
| Memo | `docs/Executive_Summary.md` / `.docx` / `.pdf` |
| My first 2022-23 notebook and the old merge file. Not reproducible, see its README | `archive/2023_original/` |
| Charts | `screenshots/` |

## How to run

```
git clone https://github.com/omkarvyas7/Data-Analytics-Portfolio.git
cd Data-Analytics-Portfolio/Are-Action-Movies-More-Successful-for-Disney-
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/run_all.py
```

Python 3.10 or newer (tested on 3.13). The command rebuilds everything: the merge, clean table, SQL outputs, charts, workbook, notebook, memo and this README, so edit the text in `src/make_docs.py`, not here. The workbook is written without calculated values, so open it in Excel once and save to see them. The SQL runs on SQLite, which ships with Python. The queries stick to CTEs and window functions, so moving them to Postgres or Redshift mostly means changing the date functions.

## Data and sources

| File | What it is | Where it came from |
|---|---|---|
| `disney_movies_total_gross.csv` | 579 Disney releases, 1937-2016, with domestic gross, inflation-adjusted gross, genre and MPAA rating | A public Disney box-office dataset (compiled by Kelly Garrett, shared on Kaggle and data.world) |
| `movies.csv` | 7,668 films, 1980-2020, with budget, worldwide gross, IMDb score, lead star and company | The [Kaggle Movie Industry dataset](https://www.kaggle.com/datasets/danielgrijalvas/movies), scraped from IMDb |
| `Actors_Raw.txt` | 500 actors with a numeric popularity `rating` | Source and date not recorded. It looks like a scrape of a movie site's popular-actors list |

I downloaded these files for the original 2022-23 project and did not keep the licence terms. Check each source page before reusing the data. The MIT licence in this repo covers my code only, not the data.

## Limitations

- Small sample. 153 films, only 20 labelled Action, so the Action interval is wide.
- Selection. 353 Disney titles have a correct budget match, but the model also needs star power, which exists only for the 500 actors in the popularity file. That leaves 153 films. A check on the larger 353-film sample (no star power) points the same way.
- Star power is the `rating` number in Actors_Raw.txt for each film's first-billed star. I don't know that list's scale or date. It's a present-day popularity snapshot applied to films from the 1980s on, it scores the voice lead in animated films, and it covers only 500 actors, so its range is narrow. "No effect" means no effect within that range.
- The data is observational. Budgets are set with expected demand in mind, so the model shows association, not causation.
- Gross is domestic only (Disney's gross file), and budgets exclude marketing. movies.csv has a worldwide gross column that this analysis does not use. Streaming and merchandise revenue are not counted.
- Disney and IMDb label genres differently (20 vs 43 Action films). The result holds under both labels.

License: MIT (code only)
