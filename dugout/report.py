"""The season report, and the class leaderboard.

INSTRUCTOR REFERENCE. The students' copy holds the same docstrings with pass.
"""

import numpy as np
import pandas as pd

from dugout.points import team_season_points
from dugout.season import add_flags, load_deliveries
from dugout.tally import BOWLER_WICKETS

CATCHES = ["caught", "caught and bowled"]


def per_match_tallies(deliveries):
    """Return one row per match per player, with everything needed to score them."""

    rows = deliveries.copy()
    rows["is_four"] = (rows["runs_off_bat"] == 4).astype(int)
    rows["is_six"] = (rows["runs_off_bat"] == 6).astype(int)
    # Byes and leg byes are not charged to the bowler
    rows["charged"] = rows["runs_off_bat"] + rows["wides"] + rows["noballs"]
    rows["credited"] = rows["wicket_kind"].isin(BOWLER_WICKETS).astype(int)
    rows["blb"] = rows["wicket_kind"].isin(["bowled", "lbw"]).astype(int)

    batting = rows.groupby(["match_id", "batter"]).agg(
        runs=("runs_off_bat", "sum"),
        balls_faced=("legal_ball", "sum"),
        fours=("is_four", "sum"),
        sixes=("is_six", "sum"),
    )
    batting.index.names = ["match_id", "player"]

    out = rows[rows["player_out"] != ""].groupby(["match_id", "player_out"]).size()
    out.index.names = ["match_id", "player"]
    batting["dismissed"] = out.reindex(batting.index).fillna(0).astype(int)

    bowling = rows.groupby(["match_id", "bowler"]).agg(
        conceded=("charged", "sum"),
        legal_balls=("legal_ball", "sum"),
        wickets=("credited", "sum"),
        bowled_or_lbw=("blb", "sum"),
    )
    bowling.index.names = ["match_id", "player"]

    # A maiden is a fact about an over, so group one level finer, then add up
    overs = rows.groupby(["match_id", "bowler", "over"]).agg(
        r=("charged", "sum"), lb=("legal_ball", "sum")
    )
    overs["maiden"] = ((overs["r"] == 0) & (overs["lb"] >= 6)).astype(int)
    maidens = overs.groupby(["match_id", "bowler"])["maiden"].sum()
    maidens.index.names = ["match_id", "player"]
    bowling["maidens"] = maidens.reindex(bowling.index).fillna(0).astype(int)

    field = rows[rows["wicket_kind"] != ""].copy()
    # A caught and bowled lists no fielder: it is the bowler's catch
    field["actor"] = np.where(field["fielder"] != "", field["fielder"], field["bowler"])
    field["catch"] = field["wicket_kind"].isin(CATCHES).astype(int)
    field["stump"] = ((field["wicket_kind"] == "stumped") & (field["fielder"] != "")).astype(int)
    field["ro"] = ((field["wicket_kind"] == "run out") & (field["fielder"] != "")).astype(int)
    fielding = field.groupby(["match_id", "actor"]).agg(
        catches=("catch", "sum"), stumpings=("stump", "sum"), run_outs=("ro", "sum")
    )
    fielding.index.names = ["match_id", "player"]

    tallies = batting.join(bowling, how="outer").join(fielding, how="outer")

    # Most batters never bowl, so the join leaves gaps. They are zeros, not gaps.
    return tallies.fillna(0).astype(int)


def add_match_points(tallies, roles):
    """Return the tallies with batting, bowling, fielding and total points added."""

    table = tallies.reset_index()
    table["role"] = table["player"].map(roles).fillna("BAT")

    # np.select takes the first condition that is true, which is what
    # "the highest bonus only" means
    milestone = np.select(
        [table["runs"] >= 100, table["runs"] >= 50, table["runs"] >= 30],
        [32, 16, 8],
        default=0,
    )
    duck = np.where(
        (table["dismissed"] > 0)
        & (table["runs"] == 0)
        & (table["balls_faced"] > 0)
        & (table["role"] != "BOWL"),
        -2,
        0,
    )
    haul = np.select(
        [table["wickets"] >= 5, table["wickets"] >= 4, table["wickets"] >= 3],
        [16, 8, 4],
        default=0,
    )

    table["batting_points"] = (
        table["runs"] + table["fours"] + 2 * table["sixes"] + milestone + duck
    )
    table["bowling_points"] = (
        25 * table["wickets"] + 8 * table["bowled_or_lbw"] + 12 * table["maidens"] + haul
    )
    table["fielding_points"] = (
        8 * table["catches"] + 12 * table["stumpings"] + 6 * table["run_outs"]
    )
    table["total_points"] = (
        table["batting_points"] + table["bowling_points"] + table["fielding_points"]
    )

    return table


def build_report(deliveries, players):
    """Return the season report: one row per player, sorted by total points."""

    roles = {player.name: player.role for player in players.values()}
    credits = {player.name: player.credits for player in players.values()}

    scored = add_match_points(per_match_tallies(deliveries), roles)

    report = scored.groupby("player").agg(
        matches=("match_id", "nunique"),
        runs=("runs", "sum"),
        balls_faced=("balls_faced", "sum"),
        fours=("fours", "sum"),
        sixes=("sixes", "sum"),
        wickets=("wickets", "sum"),
        runs_conceded=("conceded", "sum"),
        legal_balls=("legal_balls", "sum"),
        maidens=("maidens", "sum"),
        catches=("catches", "sum"),
        stumpings=("stumpings", "sum"),
        run_outs=("run_outs", "sum"),
        batting_points=("batting_points", "sum"),
        bowling_points=("bowling_points", "sum"),
        fielding_points=("fielding_points", "sum"),
        total_points=("total_points", "sum"),
    )

    # 0.00 would read as a fact about a man who never batted. It is not one.
    report["strike_rate"] = np.where(
        report["balls_faced"] > 0,
        (100 * report["runs"] / report["balls_faced"]).round(2),
        np.nan,
    )
    report["overs_bowled"] = (report["legal_balls"] / 6).round(1)
    report["economy"] = np.where(
        report["legal_balls"] > 0,
        (report["runs_conceded"] / (report["legal_balls"] / 6)).round(2),
        np.nan,
    )

    # A left-hand join on the index keeps last season's players who are no
    # longer in the league. Their credits are missing, which is the truth.
    report["credits"] = report.index.map(credits)
    report["points_per_credit"] = (report["total_points"] / report["credits"]).round(2)

    columns = [
        "player", "matches", "runs", "balls_faced", "strike_rate", "fours", "sixes",
        "wickets", "overs_bowled", "runs_conceded", "economy", "maidens",
        "catches", "stumpings", "run_outs",
        "batting_points", "bowling_points", "fielding_points", "total_points",
        "credits", "points_per_credit",
    ]

    return report.reset_index()[columns].sort_values("total_points", ascending=False)


def best_value(report, min_points=200):
    """Return the players who gave the most fantasy points per credit."""

    # A 9-credit bowler with one wicket in one match is a small sample, not a bargain
    worth_looking_at = report[report["total_points"] >= min_points]

    return worth_looking_at.sort_values("points_per_credit", ascending=False)


def class_leaderboard(teams, matches, roles):
    """Return the class leaderboard as a DataFrame, highest total first."""

    rows = []

    for team in teams:
        # The same function the API uses. One scoring rule, in one place.
        scored = team_season_points(team, matches, roles)
        rows.append(
            {
                "owner": team.owner,
                "team_name": team.team_name,
                "total_points": scored["total"],
            }
        )

    table = pd.DataFrame(rows).sort_values("total_points", ascending=False)
    table["rank"] = range(1, len(table) + 1)

    return table[["rank", "owner", "team_name", "total_points"]]


def main():
    """Build both tables, print them, and save the report to report.csv."""

    from dugout.loader import load_players, load_teams
    from dugout.matches import load_match
    from dugout.tally import player_roles

    players = load_players("data/players.csv")
    deliveries = load_deliveries()

    report = build_report(deliveries, players)
    report.to_csv("report.csv", index=False)

    print()
    print(f"Season report: {len(report)} players, saved to report.csv")
    print()
    print(report.head(10).to_string(index=False))
    print()

    print("Best value last season (200 points or more)")
    value = best_value(report)[["player", "total_points", "credits", "points_per_credit"]]
    print(value.head(10).to_string(index=False))
    print()

    roles = player_roles(players)
    teams = load_teams("data/class_teams.csv", players)
    season = [load_match(f"data/matches/match_{number:02d}.json") for number in range(1, 13)]

    print("Class leaderboard after 12 matches")
    print(class_leaderboard(teams, season, roles).to_string(index=False))
    print()


if __name__ == "__main__":
    main()
