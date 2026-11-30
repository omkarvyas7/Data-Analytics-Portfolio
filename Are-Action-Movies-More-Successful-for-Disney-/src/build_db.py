"""Load the raw files and the cleaned film table into a local SQLite database.

Tables
  disney_gross   579 Disney releases 1937-2016 (data/raw/disney_movies_total_gross.csv)
  imdb_movies    7,668 films with budget, score, star (data/raw/movies.csv)
  actors         500 actors with a popularity rating (data/raw/Actors_Raw.txt)
  merged_films   Disney x IMDb x actor merge built from the three raw files (src/build_merge.py)
  title_matches_rejected  title matches thrown out because the years were more than 1 apart
  films          cleaned analysis table (src/common.py::load_clean_films)
"""
from __future__ import annotations

import sqlite3

import pandas as pd

from common import DB_PATH, PROCESSED, RAW, load_clean_films, load_actors


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    merged = pd.read_csv(PROCESSED / "merged_films.csv")
    tables = {
        "disney_gross": pd.read_csv(RAW / "disney_movies_total_gross.csv"),
        "imdb_movies": pd.read_csv(RAW / "movies.csv"),
        "actors": load_actors()[["name", "rating", "alternative_name", "objectID"]],
        "merged_films": merged,
        "title_matches_rejected": pd.read_csv(PROCESSED / "dropped_title_mismatches.csv"),
        "films": load_clean_films(),
    }
    with sqlite3.connect(DB_PATH) as con:
        for name, df in tables.items():
            df.to_sql(name, con, index=False)
            print(f"{name:<13} {len(df):>6,} rows")


if __name__ == "__main__":
    main()
