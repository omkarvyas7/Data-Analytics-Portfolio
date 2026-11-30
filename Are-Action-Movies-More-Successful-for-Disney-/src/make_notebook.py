"""Build and execute notebooks/Disney_analysis_v2.ipynb, saving outputs in the file."""
from __future__ import annotations

import asyncio
import sys

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

import json

from common import RESULTS_JSON, ROOT

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

NB_PATH = ROOT / "notebooks" / "Disney_analysis_v2.ipynb"

CELLS = [
    ("md", """# Are Action movies more successful for Disney?
A rebuilt analysis (v2) of my earlier 2022-23 project, written up for the green-light committee. The old notebook is in `archive/2023_original/`; its numbers do not reproduce here.

**Question.** When choosing which films to green-light, should Disney favour Action projects because they earn more at the box office?

**Metric.** Domestic box-office gross, adjusted for inflation (from Disney's own gross file). Return on budget (gross / production budget) is the secondary metric.

**Data.** Disney's release list with domestic gross (579 titles, 1937-2016), joined to a public IMDb-style movies file (budget, IMDb score, lead star) and an actor popularity file. `src/build_merge.py` builds the merge from the three raw files. A film is kept only if its title matches within a year, it has a budget, and its lead star is on the 500-actor popularity list. That last rule is what sets the sample size."""),
    ("code", """import sys, json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf
from scipy import stats

ROOT = Path.cwd().parent
sys.path.insert(0, str(ROOT / 'src'))
pd.set_option('display.float_format', lambda v: f'{v:,.3f}')
pd.set_option('display.width', 140)
raw = pd.read_csv(ROOT / 'data/processed/merged_films.csv')
disney_all = pd.read_csv(ROOT / 'data/raw/disney_movies_total_gross.csv')
print('Disney release list:', disney_all.shape, '| merged films:', raw.shape)
print('Null cells in merged table:', int(raw.isna().sum().sum()))
print('Null cells in Disney list by column:', disney_all.isna().sum()[lambda s: s > 0].to_dict())
print()
print(pd.read_csv(ROOT / 'data/processed/merge_log.csv').to_string(index=False))"""),
    ("md", """## 1. Data cleaning
The merged table has no nulls. A title alone is not enough to match two films: several Disney classics share a name with a *different* film (usually a later remake) and would pick up the wrong budget. The merge therefore keeps a title match only if the Disney release year and the IMDb year are within one year of each other. The rejected matches are listed below, and the check after that confirms none got through."""),
    ("code", """display(pd.read_csv(ROOT / 'data/processed/dropped_title_mismatches.csv').rename(columns={'year': 'imdb_year'}).head(10))
df = raw.copy()
df['release_year'] = pd.to_datetime(df['release_date'], format='%d/%m/%Y').dt.year
bad = (df['release_year'] - df['year']).abs() > 1
df = df.loc[~bad].drop_duplicates(subset=['name', 'release_year'])
df = df[(df.budget > 0) & (df.total_gross > 0)].copy()
print(f'Rows: {len(raw)} merged -> {len(df)} clean ({bad.sum()} year mismatches left, 0 nulls, 0 non-positive budgets)')"""),
    ("code", """# Derived fields. Budget is scaled by the same inflation factor Disney applied to gross.
df['inflation_factor'] = df.inflation_adjusted_gross / df.total_gross
df['inflation_budget'] = df.budget * df.inflation_factor
df['roi_multiple'] = df.total_gross / df.budget
df['log_gross'] = np.log(df.inflation_adjusted_gross)
df['log_budget'] = np.log(df.inflation_budget)
df['is_action'] = (df.genre_x == 'Action').astype(int)        # Disney's own genre label (primary)
df['is_action_imdb'] = (df.genre_y == 'Action').astype(int)   # IMDb label (sensitivity check)
df['is_marvel'] = df.company.isin(['Marvel Studios', 'Marvel Entertainment']).astype(int)
df = df.rename(columns={'score': 'imdb_score', 'star_rating': 'star_power'})

# Cross-check against the shared cleaning code used by SQL, Excel and the dashboard
from common import clean_final_df
shared = clean_final_df()
assert len(shared) == len(df) and set(shared.title) == set(df.name)
print(f'Matches src/common.py cleaning: {len(shared)} films, {df.release_year.min()} to {df.release_year.max()}')"""),
    ("md", "## 2. Exploratory analysis"),
    ("code", """summary = (df.groupby('genre_x')
             .agg(films=('name', 'count'),
                  avg_gross_musd=('inflation_adjusted_gross', lambda s: s.mean() / 1e6),
                  median_gross_musd=('inflation_adjusted_gross', lambda s: s.median() / 1e6),
                  avg_budget_musd=('inflation_budget', lambda s: s.mean() / 1e6),
                  pooled_roi=('inflation_adjusted_gross', 'sum'))
             .sort_values('avg_gross_musd', ascending=False))
summary['pooled_roi'] = summary.pooled_roi / df.groupby('genre_x').inflation_budget.sum()
summary"""),
    ("code", """fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
order = summary.index[summary.films >= 3]
axes[0].boxplot([df.loc[df.genre_x == g, 'inflation_adjusted_gross'] / 1e6 for g in order], tick_labels=order, vert=False)
axes[0].set_xlabel('Inflation-adjusted gross ($M)'); axes[0].set_title('Gross distribution by genre')
for flag, col, lab in [(0, '#9aa5b1', 'Other'), (1, '#e0a526', 'Action')]:
    s = df[df.is_action == flag]
    axes[1].scatter(s.inflation_budget / 1e6, s.inflation_adjusted_gross / 1e6, c=col, label=lab, s=25)
axes[1].set_xscale('log'); axes[1].set_yscale('log'); axes[1].legend()
axes[1].set_xlabel('Adj. budget ($M, log)'); axes[1].set_ylabel('Adj. gross ($M, log)'); axes[1].set_title('Budget vs gross')
plt.tight_layout(); plt.show()
act, non = df[df.is_action == 1], df[df.is_action == 0]
print(f'Action films cost {act.inflation_budget.mean() / non.inflation_budget.mean():.2f}x as much on average '
      f'(${act.inflation_budget.mean()/1e6:,.0f}M vs ${non.inflation_budget.mean()/1e6:,.0f}M).')"""),
    ("md", """**Read-out.** Action has the highest *average* gross, but Action films also get much bigger budgets, and gross climbs steeply with budget. So the raw averages mix up two things, the genre and the money behind it. The tests below pull them apart."""),
    ("md", "## 3. Welch t-test: Action vs non-Action gross (no controls)\nI used Welch's version because it doesn't assume equal variances. The two groups differ a lot in size ([[n_action]] vs [[n_non]]) and in spread."),
    ("code", """t = stats.ttest_ind(act.inflation_adjusted_gross, non.inflation_adjusted_gross, equal_var=False)
t_log = stats.ttest_ind(act.log_gross, non.log_gross, equal_var=False)
mw = stats.mannwhitneyu(act.inflation_adjusted_gross, non.inflation_adjusted_gross)
t_roi = stats.ttest_ind(act.roi_multiple, non.roi_multiple, equal_var=False)
pd.DataFrame({
    'Action': [len(act), act.inflation_adjusted_gross.mean() / 1e6, act.inflation_adjusted_gross.median() / 1e6, act.roi_multiple.mean()],
    'Non-Action': [len(non), non.inflation_adjusted_gross.mean() / 1e6, non.inflation_adjusted_gross.median() / 1e6, non.roi_multiple.mean()]},
    index=['films', 'mean gross $M', 'median gross $M', 'mean ROI']).join(
    pd.Series({'mean gross $M': t.pvalue, 'median gross $M': mw.pvalue, 'mean ROI': t_roi.pvalue}, name='p-value'))"""),
    ("code", """print(f'Welch t on gross: t={t.statistic:.2f}, p={t.pvalue:.3f} | on log gross: p={t_log.pvalue:.3f} | Mann-Whitney p={mw.pvalue:.3f}')
print(f'Welch t on ROI: p={t_roi.pvalue:.4f} (Action mean ROI {act.roi_multiple.mean():.2f} vs {non.roi_multiple.mean():.2f})')"""),
    ("md", """**What this says.** Without controls, Action films gross more ($[[mg_a]]M vs $[[mg_n]]M on average). The Welch test gives p = [[welch_p]] and the rank-based Mann-Whitney test p = [[mw_p]]. This gap depends on the sample: on the larger [[wide_n]]-film sample (no star power needed, section 4) the same Welch test gives p = [[wide_p]]. On *return per budget dollar* the picture is unclear. Mean ROI is [[roi_a]]x for Action vs [[roi_n]]x for the rest (p = [[roi_p]]), but ROI is skewed by a few non-Action hits. The median is [[med_a]]x vs [[med_n]]x and a rank test gives p = [[roi_mw]]. Next question: does the gross advantage hold up once budget is fixed?"""),
    ("md", """## 4. Regression: does Action matter once budget, quality and star power are held constant?
Model M2: `log(gross) = b0 + b1·Action + b2·log(budget) + b3·star_power + b4·IMDb score`, fit by OLS with HC3 (heteroskedasticity-consistent) standard errors. Taking logs turns the coefficients into percentage effects and keeps a few blockbusters from dominating the fit."""),
    ("code", """MAIN = 'log_gross ~ is_action + log_budget + star_power + imdb_score'
m1 = smf.ols('log_gross ~ is_action', df).fit(cov_type='HC3')
m2 = smf.ols(MAIN, df).fit(cov_type='HC3')
summ = m2.summary()
print(summ.tables[0]); print(summ.tables[1])  # covariance type (HC3) is listed in the top table"""),
    ("code", """def effect(m, term, label):
    lo, hi = m.conf_int().loc[term]
    return {'model': label, 'n': int(m.nobs), 'R2': m.rsquared, 'Action effect %': 100 * (np.exp(m.params[term]) - 1),
            'CI low %': 100 * (np.exp(lo) - 1), 'CI high %': 100 * (np.exp(hi) - 1), 'p-value': m.pvalues[term]}

m3 = smf.ols(MAIN, df[df.is_marvel == 0]).fit(cov_type='HC3')
m4 = smf.ols(MAIN.replace('is_action', 'is_action_imdb'), df).fit(cov_type='HC3')
m5 = smf.ols(MAIN + ' + is_action:star_power + is_action:imdb_score', df).fit(cov_type='HC3')
# Larger sample: every film with a budget, star power left out (the star filter is what limits the sample)
wide = pd.read_csv(ROOT / 'data/processed/merged_films_wide.csv')
wide['log_gross'] = np.log(wide.inflation_adjusted_gross)
wide['log_budget'] = np.log(wide.budget * wide.inflation_adjusted_gross / wide.total_gross)
wide['is_action'] = (wide.genre_x == 'Action').astype(int)
wide = wide.rename(columns={'score': 'imdb_score'})
m6 = smf.ols('log_gross ~ is_action + log_budget + imdb_score', wide).fit(cov_type='HC3')
pd.DataFrame([effect(m1, 'is_action', 'M1 Action only'), effect(m2, 'is_action', 'M2 with controls'),
              effect(m3, 'is_action', 'M3 controls, Marvel excluded'),
              effect(m4, 'is_action_imdb', 'M4 controls, IMDb genre label'),
              effect(m6, 'is_action', 'M6 larger sample, no star power')]).set_index('model')"""),
    ("code", """b = m2.params
print(f"Budget: +10% budget -> {100*(1.1**b['log_budget']-1):.1f}% more gross (elasticity {b['log_budget']:.2f}, p={m2.pvalues['log_budget']:.1e})")
print(f"IMDb score: +1 point -> {100*(np.exp(b['imdb_score'])-1):.0f}% more gross (p={m2.pvalues['imdb_score']:.4f})")
print(f"Star power: +100 rating points -> {100*(np.exp(100*b['star_power'])-1):.1f}% (p={m2.pvalues['star_power']:.2f}, not significant)")
print(f"Action: {100*(np.exp(b['is_action'])-1):+.1f}% (p={m2.pvalues['is_action']:.2f}, not significant)")
print('Interaction p-values (M5):', m5.pvalues[['is_action:star_power', 'is_action:imdb_score']].round(3).to_dict())"""),
    ("md", """### Reading the coefficients
- Action: with budget, IMDb score and star power in the model, Action films earn about the same as comparable non-Action films. The estimate is [[a_pct]] and not significant, and the 95% interval runs from [[a_lo]] to [[a_hi]], so a modest effect either way can't be ruled out. The raw Action advantage comes mostly from bigger budgets.
- Budget is the strongest driver. Each 1% of extra budget goes with about [[elast]]% more gross. The 95% interval is [[el_lo]] to [[el_hi]] and includes 1, so the data don't show that gross grows more slowly than spend.
- Each extra IMDb point is associated with roughly [[score_pct]]% more gross, and that one is significant. Audience reception matters more than genre.
- Star power has no measurable effect after controls, but it is measured only for the 500 listed actors, so its range is narrow.
- Sensitivity checks: the Action result stays non-significant without Marvel, with IMDb's genre label instead of Disney's, when Action can interact with score or star power, and on the larger [[wide_n]]-film sample without star power (M6: [[m6_pct]], p = [[m6_p]])."""),
    ("md", """## 5. Limitations
- Small sample. [[n]] films, only [[n_action]] of them Action, so the Action confidence interval is wide and a modest real effect can't be ruled out.
- Selection. [[with_budget]] Disney titles have budget data and a correct match, but the model also needs star power, which exists only for the 500 actors in the popularity file. That leaves [[n]] films. The larger-sample check above leaves star power out and points the same way.
- Star power. It is the `rating` number in `Actors_Raw.txt` for each film's first-billed star. The scale and the date of that list are unknown, it is a present-day snapshot applied to older films, and for animated films it scores the voice lead.
- Budget is a confounder. Action and budget are correlated, and the model separates them statistically but can't prove causation. Budget itself is set with expected demand in mind.
- Marvel. The sample has seven Marvel films (five labelled Action by Disney), including four of the eight highest grossers. They drive much of the raw Action average.
- Metric scope. Gross is domestic only and budgets exclude marketing. International, streaming and merchandising revenue aren't included.
- Labels. Disney and IMDb disagree on genre for many films (Disney calls [[n_action]] films Action, IMDb [[n_action_imdb]]), so "Action" is a fuzzy category."""),
    ("code", """# Consistency check with the pipeline results used by README, Excel and the memo
res = json.loads((ROOT / 'data/processed/model_results.json').read_text())
assert abs(res['m2_coef']['is_action'] - m2.params['is_action']) < 1e-9
assert abs(res['welch_p'] - t.pvalue) < 1e-12 and res['m2_n'] == int(m2.nobs)
print('Notebook numbers match data/processed/model_results.json')"""),
    ("md", """## 6. Conclusion for the green-light committee
Action on its own isn't a reason to green-light a film. Action films out-gross other genres mainly because Disney spends more on them. At comparable budget, quality and star power, the genre adds no detectable box-office premium, though the interval is wide. Budget-adjusted expected return and quality signals should drive the decision, and Marvel-type franchises should be judged as franchises, not as a genre."""),
]


def tokens() -> dict:
    r = json.loads(RESULTS_JSON.read_text())
    lo, hi = r["m2_action_ci_pct"]
    el_lo, el_hi = r["m2_budget_elasticity_ci"]
    return {"n": r["clean_rows"], "n_action": r["n_action"], "n_non": r["n_non_action"],
            "n_action_imdb": r["n_action_imdb"], "with_budget": r["rows_with_budget"], "wide_n": r["wide_n"],
            "mg_a": f"{r['mean_gross_action'] / 1e6:,.0f}", "mg_n": f"{r['mean_gross_non_action'] / 1e6:,.0f}",
            "welch_p": f"{r['welch_p']:.3f}", "mw_p": f"{r['mannwhitney_p']:.3f}", "wide_p": f"{r['wide_welch_p']:.2f}",
            "roi_a": f"{r['mean_roi_action']:.2f}", "roi_n": f"{r['mean_roi_non_action']:.2f}",
            "roi_p": f"{r['welch_roi_p']:.3f}", "roi_mw": f"{r['roi_mannwhitney_p']:.2f}",
            "med_a": f"{r['median_roi_action']:.2f}", "med_n": f"{r['median_roi_non_action']:.2f}",
            "a_pct": f"{r['m2_action_pct']:+.1%}", "a_lo": f"{lo:+.0%}", "a_hi": f"{hi:+.0%}",
            "elast": f"{r['m2_budget_elasticity']:.2f}", "el_lo": f"{el_lo:.2f}", "el_hi": f"{el_hi:.2f}",
            "score_pct": f"{r['m2_score_pct_per_point'] * 100:.0f}",
            "m6_pct": f"{r['m6_action_pct']:+.0%}", "m6_p": f"{r['m6_action_p']:.2f}"}


def fill(text: str, tok: dict) -> str:
    for k, v in tok.items():
        text = text.replace(f"[[{k}]]", str(v))
    return text


def main() -> None:
    tok = tokens()
    nb = new_notebook()
    nb.cells = [new_markdown_cell(fill(s, tok)) if t == "md" else new_code_cell(s) for t, s in CELLS]
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    NotebookClient(nb, timeout=600, kernel_name="python3",
                   resources={"metadata": {"path": str(NB_PATH.parent)}}).execute()
    nbformat.write(nb, NB_PATH)
    print("executed", NB_PATH)


if __name__ == "__main__":
    main()
