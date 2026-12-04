"""Asking questions of a whole season with pandas.

INSTRUCTOR REFERENCE. The students' copy holds the same docstrings with pass.
"""

import pandas as pd

from dugout.tally import BOWLER_WICKETS

TEXT_COLUMNS = ["wicket_kind", "player_out", "fielder"]


def load_deliveries(path="data/deliveries.csv"):
    """Return the deliveries file as a DataFrame."""

    # Most rows have no wicket, so pandas would read these three as NaN
    return pd.read_csv(path).fillna({column: "" for column in TEXT_COLUMNS})


def add_flags(deliveries):
    """Return the DataFrame with four new True/False columns added."""

    flagged = deliveries.copy()

    flagged["is_four"] = flagged["runs_off_bat"] == 4
    flagged["is_six"] = flagged["runs_off_bat"] == 6
    flagged["is_wicket"] = flagged["wicket_kind"] != ""
    # A leg bye is not a dot ball, so this is total_runs and not runs_off_bat
    flagged["is_dot"] = flagged["total_runs"] == 0

    return flagged


def most_sixes(deliveries, how_many=5):
    """Return the batters who hit the most sixes, as a Series of name -> count."""

    sixes = deliveries[deliveries["runs_off_bat"] == 6]

    return sixes["batter"].value_counts().head(how_many)


def most_dot_balls(deliveries, how_many=5):
    """Return the bowlers who bowled the most dot balls, as a Series."""

    dots = deliveries[deliveries["total_runs"] == 0]

    return dots["bowler"].value_counts().head(how_many)


def highest_scoring_venue(deliveries):
    """Return a DataFrame of venue -> runs, matches and runs per match."""

    table = deliveries.groupby("venue").agg(
        total_runs=("total_runs", "sum"),
        matches=("match_id", "nunique"),
    )

    # The total on its own only says which ground hosted the most cricket
    table["runs_per_match"] = (table["total_runs"] / table["matches"]).round(1)

    return table.sort_values("runs_per_match", ascending=False)


def run_rate_by_phase(deliveries):
    """Return the run rate in each phase of the innings, as a Series."""

    phases = {
        "powerplay": deliveries["over"] < 6,
        "middle": (deliveries["over"] >= 6) & (deliveries["over"] < 15),
        "death": deliveries["over"] >= 15,
    }

    rates = {}

    for name, rows in phases.items():
        phase = deliveries[rows]
        overs = phase["legal_ball"].sum() / 6
        rates[name] = round(phase["total_runs"].sum() / overs, 2)

    return pd.Series(rates)


def strike_rates(deliveries, min_balls=200):
    """Return a DataFrame of batter -> runs, balls faced and strike rate."""

    table = deliveries.groupby("batter").agg(
        runs=("runs_off_bat", "sum"),
        balls_faced=("legal_ball", "sum"),
    )

    # Without this line a number eleven with one six tops the table
    table = table[table["balls_faced"] >= min_balls]
    table["strike_rate"] = (100 * table["runs"] / table["balls_faced"]).round(2)

    return table.sort_values("strike_rate", ascending=False)


def wickets_by_bowler(deliveries, how_many=5):
    """Return the leading wicket-takers, as a Series of name -> wickets."""

    # A run out is a wicket in the file but it is nobody's bowling wicket
    credited = deliveries[deliveries["wicket_kind"].isin(BOWLER_WICKETS)]

    return credited["bowler"].value_counts().head(how_many)


def main():
    """Print the answer to each question, with a heading, so the output reads."""

    deliveries = add_flags(load_deliveries())

    print(f"\nLast season: {len(deliveries)} balls, "
          f"{deliveries['match_id'].nunique()} matches, "
          f"{deliveries['venue'].nunique()} grounds\n")

    print("1. Most sixes")
    print(most_sixes(deliveries).to_string(), "\n")

    print("2. Most dot balls bowled")
    print(most_dot_balls(deliveries).to_string(), "\n")

    print("3. Highest scoring ground")
    print(highest_scoring_venue(deliveries).to_string(), "\n")

    print("4. Run rate by phase of the innings")
    print(run_rate_by_phase(deliveries).to_string(), "\n")

    print("5. Fastest scorers (200 balls or more)")
    print(strike_rates(deliveries).head(5).to_string(), "\n")

    print("6. Leading wicket-takers")
    print(wickets_by_bowler(deliveries).to_string(), "\n")


if __name__ == "__main__":
    main()
