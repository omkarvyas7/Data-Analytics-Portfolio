"""Build the film-level merge from the three raw files, so every number traces back to a source.

Inputs (data/raw):
  disney_movies_total_gross.csv   Disney releases with domestic gross and Disney's genre label
  movies.csv                      IMDb-style films with budget, score, lead star and company
  Actors_Raw.txt                  500 actors with a popularity rating (the "star power" variable)

Rules, in order:
  1. Join Disney to IMDb on title, and keep the pair only if the release years are within 1 year.
     Title alone is not enough: the 1991 Beauty and the Beast would pick up the 2017 remake's budget.
  2. Keep films with a budget.
  3. Keep films whose lead star is in the 500-actor list. This is the rule that sets the sample size.
  4. One row per (title, release year).

Writes to data/processed:
  merged_films.csv               the analysis table, one row per film (all four rules)
  merged_films_wide.csv          same without rule 3, star power blank for unlisted stars; used for a
                                 larger-sample check that leaves star power out
  merge_log.csv                  rows left after each rule
  dropped_title_mismatches.csv   title matches rejected because the years were more than 1 apart
"""
from __future__ import annotations

import pandas as pd

from common import PROCESSED, RAW, load_actors


def _shape(b: pd.DataFrame) -> pd.DataFrame:
    """Column names the cleaning step expects."""
    return pd.DataFrame({
        "name": b["movie_title"],
        "release_date": pd.to_datetime(b["release_date"]).dt.strftime("%d/%m/%Y"),
        "genre_x": b["genre_x"],
        "mpaa_rating": b["mpaa_rating"],
        "total_gross": b["total_gross"],
        "inflation_adjusted_gross": b["inflation_adjusted_gross"],
        "genre_y": b["genre_y"],
        "year": b["year"],
        "score": b["score"],
        "votes": b["votes"],
        "director": b["director"],
        "star": b["star"],
        "budget": b["budget"],
        "company": b["company"],
        "runtime": b["runtime"],
        "star_rating": b["star_rating"],
    }).sort_values(["year", "name"]).reset_index(drop=True)


def build() -> dict[str, pd.DataFrame]:
    disney = pd.read_csv(RAW / "disney_movies_total_gross.csv")
    disney["disney_year"] = pd.to_datetime(disney["release_date"]).dt.year
    movies = pd.read_csv(RAW / "movies.csv")
    actors = load_actors()[["name", "rating"]].rename(columns={"name": "star", "rating": "star_rating"})
    actors = actors.drop_duplicates("star")

    log = [("Disney releases (disney_movies_total_gross.csv)", len(disney))]

    both = disney.merge(movies, left_on="movie_title", right_on="name", how="inner", suffixes=("_x", "_y"))
    log.append(("Title matches with IMDb file (before any year check)", len(both)))

    far = (both["disney_year"] - both["year"]).abs() > 1
    rejected = (both.loc[far, ["movie_title", "disney_year", "year"]]
                .rename(columns={"movie_title": "name", "disney_year": "release_year"})
                .sort_values("name"))
    both = both[~far]
    log.append(("Release years within 1 year", len(both)))

    both = both[both["budget"].notna() & (both["budget"] > 0)]
    log.append(("Has a budget", len(both)))

    wide = both.merge(actors, on="star", how="left")
    listed = wide[wide["star_rating"].notna()]
    log.append(("Lead star is in the 500-actor popularity list", len(listed)))

    listed = listed.drop_duplicates(["movie_title", "disney_year"])
    wide = wide.drop_duplicates(["movie_title", "disney_year"])
    log.append(("One row per title and release year", len(listed)))

    return {"merged_films": _shape(listed), "merged_films_wide": _shape(wide),
            "merge_log": pd.DataFrame(log, columns=["step", "rows"]),
            "dropped_title_mismatches": rejected}


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out = build()
    for name, df in out.items():
        df.to_csv(PROCESSED / f"{name}.csv", index=False)
    print(out["merge_log"].to_string(index=False))


if __name__ == "__main__":
    main()
