"""Write the memo (md/docx/pdf) and README.md.

The numbers come from data/processed/model_results.json and the SQL outputs. The memo is built once
(`memo_sections`) and written to all three formats, so the .md, .docx and .pdf carry the same content.
"""
from __future__ import annotations

import json
import math

import pandas as pd
from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from common import DOCS, RESULTS_JSON, ROOT, SHOTS, SQL_OUT


def m(x):  # dollars -> "$206M"
    return f"${x / 1e6:,.0f}M"


def m1(x):  # dollars -> "$248.6M" (one decimal, for small differences)
    return f"${x / 1e6:,.1f}M"


def facts() -> dict:
    r = json.loads(RESULTS_JSON.read_text())
    seg = pd.read_csv(SQL_OUT / "07_marvel_vs_non_marvel.csv").set_index("segment")
    c = r["m2_coef"]

    def pred(action, budget=150e6, score=6.8, star=800):
        return math.exp(c["Intercept"] + c["is_action"] * action + c["log_budget"] * math.log(budget)
                        + c["star_power"] * star + c["imdb_score"] * score) * r["smearing_factor"]

    marvel = seg.loc[seg.index.str.startswith("1")].iloc[0]
    act_nm = seg.loc[seg.index.str.startswith("2")].iloc[0]
    other = seg.loc[seg.index.str.startswith("3")].iloc[0]
    lo, hi = r["m2_action_ci_pct"]
    wi_non = pred(0)
    return dict(r=r, marvel=marvel, act_nm=act_nm, other=other,
                gross_premium=r["mean_gross_action"] / r["mean_gross_non_action"] - 1,
                budget_ratio=r["mean_budget_action"] / r["mean_budget_non_action"],
                double_budget=2 ** r["m2_budget_elasticity"] - 1,
                half_point=math.exp(c["imdb_score"] * 0.5) - 1,
                wi_action=pred(1), wi_non=wi_non, wi_score_up=pred(1, score=7.3),
                wi_band=(wi_non * (1 + lo), wi_non * (1 + hi)))


def findings(f) -> list[str]:
    r = f["r"]
    el_lo, el_hi = r["m2_budget_elasticity_ci"]
    return [
        f"Without controls, Action films do gross more: {m(r['mean_gross_action'])} vs {m(r['mean_gross_non_action'])} on average "
        f"(+{f['gross_premium']:.0%}). A Welch t-test gives p = {r['welch_p']:.3f} and a rank test p = {r['mannwhitney_p']:.3f}. "
        f"The gap depends on the sample: on the larger {r['wide_n']}-film sample, which doesn't need star power, "
        f"it is {m(r['wide_mean_gross_action'])} vs {m(r['wide_mean_gross_non_action'])} and not significant (p = {r['wide_welch_p']:.2f}).",
        f"Most of that gap is budget. Action films cost {f['budget_ratio']:.2f}x as much. With budget, IMDb score and star power "
        f"held constant, the Action effect is {r['m2_action_pct']:+.1%} (95% CI {r['m2_action_ci_pct'][0]:+.0%} to "
        f"{r['m2_action_ci_pct'][1]:+.0%}, p = {r['m2_p']['is_action']:.2f}). That is not statistically significant, and the interval "
        f"is wide, so a modest effect either way can't be ruled out. The larger {r['wide_n']}-film sample, with no star power in the "
        f"model, gives {r['m6_action_pct']:+.0%} (CI {r['m6_action_ci_pct'][0]:+.0%} to {r['m6_action_ci_pct'][1]:+.0%}, p = {r['m6_action_p']:.2f}).",
        f"Budget and quality are what move gross. A 1% bigger budget goes with about {r['m2_budget_elasticity']:.2f}% more gross "
        f"(95% CI {el_lo:.2f} to {el_hi:.2f}). The interval includes 1, so the data don't show diminishing returns to budget. "
        f"One extra IMDb point goes with +{r['m2_score_pct_per_point']:.0%} gross (p = {r['m2_p']['imdb_score']:.4f}). "
        f"Star power shows no effect (p = {r['m2_p']['star_power']:.2f}). The model has R-squared {r['m2_r2']:.2f} on n = {r['m2_n']} films.",
        f"Return per budget dollar doesn't separate the groups clearly. Mean ROI is {r['mean_roi_action']:.2f}x for Action vs "
        f"{r['mean_roi_non_action']:.2f}x for other films (Welch p = {r['welch_roi_p']:.3f}), but a few non-Action hits pull that mean up. "
        f"Median ROI is {r['median_roi_action']:.2f}x vs {r['median_roi_non_action']:.2f}x, pooled ROI is {r['pooled_roi_action']:.2f}x vs "
        f"{r['pooled_roi_non_action']:.2f}x, and a rank test gives p = {r['roi_mannwhitney_p']:.2f}.",
        f"Marvel is the outlier. Its {int(f['marvel'].films)} films are {f['marvel'].films / r['clean_rows']:.1%} of the sample but earn "
        f"{f['marvel'].pct_of_revenue:.1f}% of sample revenue, at a pooled {f['marvel'].pooled_roi:.2f}x ROI. Without Marvel, the Action "
        f"effect is {r['m3_action_pct']:+.1%} (p = {r['m3_action_p']:.2f}). In the top budget third, Action films average "
        f"{m(r['top_band_mean_gross_action'])} vs {m(r['top_band_mean_gross_non_action'])} for other films, but "
        f"{r['top_band_n_action_marvel']} of those {r['top_band_n_action']} Action films are Marvel. Without them the Action average is "
        f"{m(r['top_band_mean_gross_action_ex_marvel'])}.",
    ]


def recommendation(f) -> list[str]:
    r = f["r"]
    lo, hi = f["wi_band"]
    el_lo, el_hi = r["m2_budget_elasticity_ci"]
    return [
        "Don't use genre alone as a green-light criterion. Judge each project on budget-adjusted expected return and quality. "
        "The what-if sheet in excel/Disney_Genre_Performance.xlsx works as a first-pass screen, not a forecast.",
        f"Put quality ahead of spend. In the model, +0.5 IMDb points is worth about +{f['half_point']:.0%} gross. Doubling the budget "
        f"adds about {f['double_budget']:.0%} (elasticity {r['m2_budget_elasticity']:.2f}, interval {el_lo:.2f} to {el_hi:.2f}).",
        f"Treat Marvel-type franchises as a separate portfolio. They are not evidence that Action works: non-Marvel Action returned "
        f"{f['act_nm'].pooled_roi:.2f}x per budget dollar vs {f['other'].pooled_roi:.2f}x for other genres.",
        f"Worked example from the What_If sheet: a $150M film with a 6.8 IMDb score and star power 800 is expected to gross "
        f"{m1(f['wi_non'])} as non-Action and {m1(f['wi_action'])} as Action, a difference of {m1(abs(f['wi_non'] - f['wi_action']))}. "
        f"Allowing for the Action interval, the Action figure could sit anywhere from {m(lo)} to {m(hi)}. Raising the expected "
        f"score to 7.3 lifts the Action figure to {m(f['wi_score_up'])}.",
    ]


def limits(f) -> list[str]:
    r = f["r"]
    return [
        f"Small sample. {r['clean_rows']} films, only {r['n_action']} labelled Action, so the Action interval is wide.",
        f"Selection. {r['rows_with_budget']} Disney titles have a correct budget match, but the model also needs star power, which "
        f"exists only for the 500 actors in the popularity file. That leaves {r['clean_rows']} films. A check on the larger "
        f"{r['wide_n']}-film sample (no star power) points the same way.",
        "Star power is the `rating` number in Actors_Raw.txt for each film's first-billed star. I don't know that list's scale or "
        "date. It's a present-day popularity snapshot applied to films from the 1980s on, it scores the voice lead in animated films, "
        "and it covers only 500 actors, so its range is narrow. \"No effect\" means no effect within that range.",
        "The data is observational. Budgets are set with expected demand in mind, so the model shows association, not causation.",
        "Gross is domestic only (Disney's gross file), and budgets exclude marketing. movies.csv has a worldwide gross column that "
        "this analysis does not use. Streaming and merchandise revenue are not counted.",
        f"Disney and IMDb label genres differently ({r['n_action']} vs {r['n_action_imdb']} Action films). The result holds under both labels.",
    ]


BOTTOM_LINE = ("Action films earn more at the box office mainly because Disney spends more on them. At comparable budget, quality "
               "and star power, Action adds no detectable premium ({pct}, p = {p}), though the interval is wide ({lo} to {hi}). "
               "Green-light decisions should rest on budget-adjusted expected return and quality, not on genre.")


def memo_sections(f) -> dict:
    r = f["r"]
    return dict(
        title="Executive summary: Are Action movies more successful for Disney?",
        header=["To: Studio leadership, green-light committee", "From: Business analytics"],
        scope=f"{r['clean_rows']} Disney releases, {r['year_min']}-{r['year_max']}, with budget and star power data. "
              "Gross is domestic, inflation-adjusted.",
        bottom=BOTTOM_LINE.format(pct=f"{r['m2_action_pct']:+.1%}", p=f"{r['m2_p']['is_action']:.2f}",
                                  lo=f"{r['m2_action_ci_pct'][0]:+.0%}", hi=f"{r['m2_action_ci_pct'][1]:+.0%}"),
        findings=findings(f),
        table=[("Metric", "Action", "Non-Action"),
               ("Films", str(r["n_action"]), str(r["n_non_action"])),
               ("Average adj. gross", m(r["mean_gross_action"]), m(r["mean_gross_non_action"])),
               ("Average adj. budget", m(r["mean_budget_action"]), m(r["mean_budget_non_action"])),
               ("Mean ROI (gross/budget)", f"{r['mean_roi_action']:.2f}x", f"{r['mean_roi_non_action']:.2f}x"),
               ("Median ROI", f"{r['median_roi_action']:.2f}x", f"{r['median_roi_non_action']:.2f}x")],
        recommendation=recommendation(f),
        method=(f"Disney's gross file ({r['raw_disney_titles']} titles) was joined to a public movies file on title. "
                f"{r['title_matches']} titles matched. {r['rows_year_rejected']} of those matched a different film (usually a later "
                f"remake, with a release year more than one year apart) and were rejected. {r['rows_with_budget']} of the rest have "
                f"a budget, and {r['rows_in_star_list']} also have a lead star on the 500-actor popularity list. A Welch t-test "
                "compared Action and non-Action gross. An OLS regression of log gross on Action, log budget, star power and IMDb score, "
                "with HC3 standard errors, separated the genre effect from budget. The model was re-run without Marvel, with IMDb's "
                "genre label, with Action interactions, and on the larger sample without star power."),
        limits=limits(f),
        next_steps=["Re-run the model on worldwide gross (the gross column in movies.csv) as a check on the domestic-only result.",
                    "Add marketing spend if it can be sourced.",
                    "Re-run as new releases close their theatrical window.",
                    "Pilot the What_If screen on the next three green-light submissions and compare with actuals."],
    )


def memo_md(f) -> str:
    s = memo_sections(f)
    out = [f"# {s['title']}", ""] + [f"**{h.split(':')[0]}:**{h.split(':', 1)[1]}  " for h in s["header"]] + [
        f"**Scope:** {s['scope']}", "",
        "## Bottom line", s["bottom"], "",
        "## Findings"] + [f"{i}. {x}" for i, x in enumerate(s["findings"], 1)] + [
        "", "![Action premium by model](../screenshots/chart_action_effect.png)", "",
        "## Key numbers", ""]
    t = s["table"]
    out += ["| " + " | ".join(t[0]) + " |", "|---|---|---|"] + ["| " + " | ".join(row) + " |" for row in t[1:]]
    out += ["", "## Recommendation for green-lighting decisions"] + [f"- {x}" for x in s["recommendation"]]
    out += ["", "## Method", s["method"], "", "## Limitations"] + [f"- {x}" for x in s["limits"]]
    out += ["", "## Next steps"] + [f"- {x}" for x in s["next_steps"]] + [""]
    return "\n".join(out)


def memo_docx(f, path):
    s = memo_sections(f)
    d = Document()
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(11)
    d.add_heading(s["title"], 1)
    d.add_paragraph("\n".join(s["header"]) + f"\nScope: {s['scope']}")
    d.add_heading("Bottom line", 2)
    d.add_paragraph(s["bottom"])
    d.add_heading("Findings", 2)
    for x in s["findings"]:
        d.add_paragraph(x, style="List Number")
    d.add_picture(str(SHOTS / "chart_action_effect.png"), width=Inches(6))
    d.add_heading("Key numbers", 2)
    t = d.add_table(rows=len(s["table"]), cols=3)
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(s["table"]):
        for j, v in enumerate(row):
            t.cell(i, j).text = v
    d.add_heading("Recommendation for green-lighting decisions", 2)
    for x in s["recommendation"]:
        d.add_paragraph(x, style="List Bullet")
    d.add_heading("Method", 2)
    d.add_paragraph(s["method"])
    d.add_heading("Limitations", 2)
    for x in s["limits"]:
        d.add_paragraph(x, style="List Bullet")
    d.add_heading("Next steps", 2)
    for x in s["next_steps"]:
        d.add_paragraph(x, style="List Bullet")
    d.save(path)


def memo_pdf(f, path):
    s = memo_sections(f)
    ss = getSampleStyleSheet()
    body = ss["BodyText"]
    tbl = Table([list(row) for row in s["table"]])
    tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b73")),
                             ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                             ("GRID", (0, 0), (-1, -1), .5, colors.grey)]))

    def bullets(items, kind="bullet"):
        return ListFlowable([ListItem(Paragraph(x, body)) for x in items], bulletType=kind)

    story = [Paragraph(s["title"], ss["Title"]),
             Paragraph(" ".join(s["header"]) + f" Scope: {s['scope']}", body),
             Paragraph("Bottom line", ss["Heading2"]), Paragraph(s["bottom"], body),
             Paragraph("Findings", ss["Heading2"]), bullets(s["findings"], "1"),
             Spacer(1, 6), Image(str(SHOTS / "chart_action_effect.png"), width=6 * inch, height=3 * inch),
             Paragraph("Key numbers", ss["Heading2"]), tbl, Spacer(1, 8),
             Paragraph("Recommendation", ss["Heading2"]), bullets(s["recommendation"]),
             Paragraph("Method", ss["Heading2"]), Paragraph(s["method"], body),
             Paragraph("Limitations", ss["Heading2"]), bullets(s["limits"]),
             Paragraph("Next steps", ss["Heading2"]), bullets(s["next_steps"])]
    SimpleDocTemplate(str(path), pagesize=letter, leftMargin=.8 * inch, rightMargin=.8 * inch,
                      topMargin=.7 * inch, bottomMargin=.7 * inch).build(story)


def readme(f) -> str:
    r = f["r"]
    sig = "is not statistically significant" if not r["action_significant_controls"] else "is statistically significant"
    lines = [
        "# Are Action Movies More Successful for Disney?",
        "",
        "Action films seem to dominate Disney's box office, so should the studio favour them when deciding what to green-light?",
        "",
        f"Short answer: no. Action films do gross more on average, but they also get much bigger budgets. Once budget is "
        f"controlled, the Action effect {sig} (p = {r['m2_p']['is_action']:.2f}), though the interval is wide "
        f"({r['m2_action_ci_pct'][0]:+.0%} to {r['m2_action_ci_pct'][1]:+.0%}).",
        "",
        "Built with SQL (SQLite, window functions), Excel (COUNTIFS/AVERAGEIFS/SUMIFS, XLOOKUP, INDEX/MATCH, a what-if model), "
        "a CSV extract and layout spec for a dashboard, Python (pandas, SciPy, statsmodels, matplotlib) and a short Word/PDF memo.",
        "",
        "![Dashboard preview](screenshots/dashboard.png)",
        "",
        "*A mock-up. It is a matplotlib render of the layout in `dashboard/dashboard_spec.md`, drawn from "
        "`dashboard/tableau_extract.csv`. No Tableau workbook is included.*",
        "",
        "## What I found",
        "",
    ] + [f"- {x}" for x in findings(f)] + [
        "",
        "![Action premium by model](screenshots/chart_action_effect.png)",
        "",
        "## What I'd recommend",
        "",
    ] + [f"- {x}" for x in recommendation(f)] + [
        "",
        "The memo version for leadership is [docs/Executive_Summary.md](docs/Executive_Summary.md) (also as .docx and .pdf).",
        "",
        "## How I got there",
        "",
        f"`src/build_merge.py` builds the film table from the three raw files. Disney's gross file ({r['raw_disney_titles']} titles) "
        f"is joined to a public movies file on title. {r['title_matches']} titles match, but {r['rows_year_rejected']} of those matched a "
        f"different film with the same name (the 1991 Beauty and the Beast got the 2017 remake's budget, for example), so a match "
        f"counts only if the two release years are within one year. {r['rows_with_budget']} films have a budget. The model also needs "
        f"star power, which exists only for the 500 actors in the popularity file, and that leaves {r['clean_rows']} films. "
        "Every step and its row count is in `data/processed/merge_log.csv`.",
        "",
        "From there I ran SQL for profiling and the genre and ROI cuts, a Welch t-test on raw gross, and an OLS model of log gross "
        "on Action, log budget, star power and IMDb score with HC3 standard errors. To see if the answer moved, I re-ran it "
        "without Marvel, with IMDb's genre label instead of Disney's, with Action interactions, and on the larger sample without "
        "star power. The Action effect stayed non-significant each time.",
        "",
        "| | |",
        "|---|---|",
        "| ![Gross by genre](screenshots/chart_gross_by_genre.png) | ![Budget vs gross](screenshots/chart_budget_vs_gross.png) |",
        "",
        "## What's in the repo",
        "",
        "| Piece | Where |",
        "|---|---|",
        "| Raw sources: Disney gross, movies.csv, Actors_Raw.txt | `data/raw/` |",
        "| The merge built from them, with a row count after every rule | `src/build_merge.py`, `data/processed/merged_films.csv`, `merge_log.csv` |",
        "| Eight SQL queries: quality checks, genre/decade revenue, ROI, rankings, star power, Marvel, budget bands | `sql/01`-`08`, results in `data/processed/sql_outputs/` |",
        "| Cleaning steps and row counts | `src/common.py`, `data/processed/cleaning_log.csv` |",
        "| Excel workbook with genre KPIs, a title lookup and a what-if sheet, all live formulas | `excel/Disney_Genre_Performance.xlsx` |",
        "| Dashboard extract and layout spec | `dashboard/tableau_extract.csv`, `dashboard/dashboard_spec.md` |",
        "| Statistics (t-tests, regressions) | `notebooks/Disney_analysis_v2.ipynb` (executed), `src/analysis.py` |",
        "| Memo | `docs/Executive_Summary.md` / `.docx` / `.pdf` |",
        "| My first 2022-23 notebook and the old merge file. Not reproducible, see its README | `archive/2023_original/` |",
        "| Charts | `screenshots/` |",
        "",
        "## How to run",
        "",
        "```",
        "git clone https://github.com/omkarvyas7/Data-Analytics-Portfolio.git",
        "cd Data-Analytics-Portfolio/Are-Action-Movies-More-Successful-for-Disney-",
        "python -m venv .venv",
        ".venv\\Scripts\\activate          # macOS/Linux: source .venv/bin/activate",
        "pip install -r requirements.txt",
        "python src/run_all.py",
        "```",
        "",
        "Python 3.10 or newer (tested on 3.13). The command rebuilds everything: the merge, clean table, SQL outputs, charts, "
        "workbook, notebook, memo and this README, so edit the text in `src/make_docs.py`, not here. The workbook is written without "
        "calculated values, so open it in Excel once and save to see them. The SQL runs on SQLite, which ships with Python. The queries stick to CTEs and "
        "window functions, so moving them to Postgres or Redshift mostly means changing the date functions.",
        "",
        "## Data and sources",
        "",
        "| File | What it is | Where it came from |",
        "|---|---|---|",
        "| `disney_movies_total_gross.csv` | 579 Disney releases, 1937-2016, with domestic gross, inflation-adjusted gross, genre and MPAA rating | A public Disney box-office dataset (compiled by Kelly Garrett, shared on Kaggle and data.world) |",
        "| `movies.csv` | 7,668 films, 1980-2020, with budget, worldwide gross, IMDb score, lead star and company | The [Kaggle Movie Industry dataset](https://www.kaggle.com/datasets/danielgrijalvas/movies), scraped from IMDb |",
        "| `Actors_Raw.txt` | 500 actors with a numeric popularity `rating` | Source and date not recorded. It looks like a scrape of a movie site's popular-actors list |",
        "",
        "I downloaded these files for the original 2022-23 project and did not keep the licence terms. Check each source page before "
        "reusing the data. The MIT licence in this repo covers my code only, not the data.",
        "",
        "## Limitations",
        "",
    ] + [f"- {x}" for x in limits(f)] + ["", "License: MIT (code only)", ""]
    return "\n".join(lines)


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    f = facts()
    (DOCS / "Executive_Summary.md").write_text(memo_md(f), encoding="utf-8")
    memo_docx(f, DOCS / "Executive_Summary.docx")
    memo_pdf(f, DOCS / "Executive_Summary.pdf")
    (ROOT / "README.md").write_text(readme(f), encoding="utf-8")
    print("memo (md/docx/pdf) + README written")


if __name__ == "__main__":
    main()
