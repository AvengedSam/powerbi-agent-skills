# Recorded eval results

Each case ran once with the skill and once without it (same model, same prompt, same files).
Scores are the checks in each case's `checks.json`, graded by `tools/grade_runs.py`.

| Skill | Case | With skill | Without skill | Tokens with / without | Seconds with / without |
|---|---|---|---|---|---|
| dax-review | clean-taxi-measures | 3/3 | 3/3 | 109722 / 114652 | 100 / 138 |
| dax-review | flawed-bramble-measures | 6/6 | 6/6 | 120977 / 109785 | 294 / 141 |
| report-layout-check | clean-taxi-report | 3/3 | 2/3 | 111804 / 135649 | 197 / 246 |
| report-layout-check | flawed-bramble-page | 5/5 | 4/5 | 112515 / 109386 | 197 / 199 |
| star-schema-review | clean-hotel-model | 3/3 | 3/3 | 123183 / 121993 | 161 / 179 |
| star-schema-review | flawed-bramble-model | 5/5 | 5/5 | 116544 / 109341 | 147 / 152 |

Overall: 25/25 checks passed with the skill (100%), 23/25 without (92%).
