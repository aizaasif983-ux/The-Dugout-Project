"""Fantasy scoring with NumPy.

INSTRUCTOR REFERENCE. The students' copy of this file holds the same docstrings
with pass in place of every body.

The scoring rules are the frozen course rules:

    Batting   1 point per run
              +1 per four, +2 per six
              bonus +8 at 30 runs, +16 at 50, +32 at 100 (the highest one only)
              -2 for a duck, unless the player's role is BOWL
    Bowling   25 per wicket (run outs are not the bowler's wicket)
              +8 if the wicket was bowled or lbw
              +12 per maiden over
              haul bonus +4 at 3 wickets, +8 at 4, +16 at 5 (the highest only)
    Fielding  8 per catch, 12 per stumping, 6 per run out
    Captain   points x 2        Vice-captain   points x 1.5
    Excluded  super overs; wides and no-balls are not balls faced
"""

import numpy as np

from dugout.tally import match_arrays

RUNS_BONUS = [(100, 32), (50, 16), (30, 8)]
HAUL_BONUS = [(5, 16), (4, 8), (3, 4)]

CAPTAIN_MULTIPLIER = 2.0
VICE_CAPTAIN_MULTIPLIER = 1.5


# ---------------------------------------------------------------------------
# Session 9, part 1
# ---------------------------------------------------------------------------

def total_runs(runs_off_bat):
    """Return the total runs scored off the bat."""

    return int(runs_off_bat.sum())


def count_boundaries(runs_off_bat, value):
    """Return how many balls went for exactly `value` runs off the bat."""

    # (array == value) is an array of True and False; True counts as 1
    return int((runs_off_bat == value).sum())


def balls_faced(legal_ball):
    """Return the number of balls faced."""

    return int(legal_ball.sum())


def strike_rate(runs_off_bat, legal_ball):
    """Return runs per 100 balls faced, rounded to 2 decimal places."""

    balls = balls_faced(legal_ball)

    if balls == 0:
        return 0.0

    return round(100 * total_runs(runs_off_bat) / balls, 2)


# ---------------------------------------------------------------------------
# Session 9, part 2
# ---------------------------------------------------------------------------

def highest_bonus(value, table):
    """Return the largest bonus the value has earned, or 0 if it earned none."""

    # The table is biggest first, so the first threshold reached is the highest
    for threshold, bonus in table:
        if value >= threshold:
            return bonus

    return 0


def is_duck(runs_off_bat, legal_ball, dismissed, role):
    """Return True if this innings is a duck that costs the player 2 points."""

    return bool(
        dismissed
        and total_runs(runs_off_bat) == 0
        and balls_faced(legal_ball) > 0
        and role != "BOWL"
    )


def batting_points(card, role):
    """Return the batting points in one tally card."""

    runs = card["runs_off_bat"]
    legal = card["legal_ball"]

    points = total_runs(runs)
    points += count_boundaries(runs, 4)
    points += 2 * count_boundaries(runs, 6)
    points += highest_bonus(total_runs(runs), RUNS_BONUS)

    if is_duck(runs, legal, card["dismissed"], role):
        points -= 2

    return points


# ---------------------------------------------------------------------------
# Session 9, part 3
# ---------------------------------------------------------------------------

def overs_bowled(bowl_legal):
    """Return the number of overs bowled, as a number such as 3.5."""

    return int(bowl_legal.sum()) / 6


def economy(conceded, bowl_legal):
    """Return runs conceded per over, rounded to 2 decimal places."""

    overs = overs_bowled(bowl_legal)

    if overs == 0:
        return 0.0

    return round(int(conceded.sum()) / overs, 2)


def maiden_overs(conceded, bowl_legal, bowl_over):
    """Return how many maiden overs this bowler bowled."""

    maidens = 0

    # The question is asked per over, so walk the overs this bowler appears in
    for over in np.unique(bowl_over):
        in_this_over = bowl_over == over  # a True/False array, one per ball

        if conceded[in_this_over].sum() == 0 and bowl_legal[in_this_over].sum() >= 6:
            maidens += 1

    return maidens


def bowling_points(card):
    """Return the bowling points in one tally card."""

    wickets = card["wickets_credited"]

    points = 25 * wickets
    points += 8 * card["bowled_or_lbw"]
    points += 12 * maiden_overs(card["conceded"], card["bowl_legal"], card["bowl_over"])
    points += highest_bonus(wickets, HAUL_BONUS)

    return points


def fielding_points(card):
    """Return the fielding points in one tally card."""

    return 8 * card["catches"] + 12 * card["stumpings"] + 6 * card["run_outs"]


def innings_worm(runs_off_bat):
    """Return the running total of the innings, ball by ball, as an array."""

    return np.cumsum(runs_off_bat)


# ---------------------------------------------------------------------------
# Session 10
# ---------------------------------------------------------------------------

def card_points(card, role):
    """Return everything one player earned in one match, as a dict."""

    batting = batting_points(card, role)
    bowling = bowling_points(card)
    fielding = fielding_points(card)

    return {
        "batting": batting,
        "bowling": bowling,
        "fielding": fielding,
        "total": batting + bowling + fielding,
        "role": role,
    }


def score_match(match, roles):
    """Return a dict of player name -> the dict that card_points returns."""

    return {
        name: card_points(card, roles.get(name, "BAT"))
        for name, card in match_arrays(match).items()
    }


def multiplier_for(player, team):
    """Return 2.0 if this player is the team's captain, 1.5 if vice, else 1.0."""

    if team.captain is not None and player.player_id == team.captain.player_id:
        return CAPTAIN_MULTIPLIER

    if team.vice_captain is not None and player.player_id == team.vice_captain.player_id:
        return VICE_CAPTAIN_MULTIPLIER

    return 1.0


def team_match_points(team, match, roles):
    """Return what one fantasy team scored in one match."""

    scored = score_match(match, roles)
    breakdown = []
    total = 0.0

    for player in team.players:
        # A pick who did not play is not in the match file at all
        card = scored.get(player.name)
        base = card["total"] if card else 0
        multiplier = multiplier_for(player, team)
        points = base * multiplier

        breakdown.append(
            {
                "name": player.name,
                "base": base,
                "multiplier": multiplier,
                "points": points,
            }
        )
        total += points

    return {"total": round(total, 1), "players": breakdown}


def team_season_points(team, matches, roles):
    """Return what one fantasy team has scored across several matches."""

    per_match = [team_match_points(team, match, roles)["total"] for match in matches]

    return {"total": round(sum(per_match), 1), "per_match": per_match}
