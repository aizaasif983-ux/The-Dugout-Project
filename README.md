# Dugout — Week 3 reference solution

**Instructor copy. Do not share before Session 12 is finished.**

Every function the students write, written. Same docstrings, bodies filled in,
nothing clever and nothing they have not been taught.

```
python check_points.py     # 42 right, 0 wrong
python check_report.py     # every column matches
python score.py
python -m dugout.season
python -m dugout.report
```

`dugout/points.py`, `season.py` and `report.py` are the three files that differ
from the starter, plus the `/teams/{id}/points` endpoint at the end of
`dugout/api.py`.

The answer keys in `data/` were generated from this solution and cross-checked,
player by player, against `Week 2/4 Code/instructor-tools/points.py` over the
whole of last season. All 127 players agree to the point.

`data/my_team.csv` holds Ayesha's team so that `score.py` runs out of the box.
The students' copy has the usual empty template.
