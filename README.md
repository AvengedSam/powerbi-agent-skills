# Power BI agent skills

Three agent skills for reviewing Power BI projects saved in the PBIP format (a TMDL semantic model and a PBIR report). They work with Claude Code and other coding agents that read `SKILL.md` files.

| Skill | What it reviews | Checker script |
|---|---|---|
| [dax-review](skills/dax-review/SKILL.md) | Measures and calculated columns: division without DIVIDE, IFERROR, FILTER over whole tables, EARLIER, time intelligence without a date table, missing formats and descriptions | `dax_lint.py`, 11 rules |
| [star-schema-review](skills/star-schema-review/SKILL.md) | Model design: both-way and many-to-many relationships, snowflakes, text keys, the date table, auto date/time, visible keys, implicit measures | `model_check.py`, 12 rules |
| [report-layout-check](skills/report-layout-check/SKILL.md) | Report pages: overlaps, visuals off the page, edges that nearly line up, uneven gaps, cramped charts, too many slicers, alt text, small text | `layout_check.py`, 10 rules |

## How they work

Each skill is two parts. A Python script reads the project files and lists everything that matches a known bad pattern, with a rule ID. Then the agent reads the flagged code itself, decides which findings are real problems in this model, adds the things a script can't judge, and writes a review with fixes (corrected DAX, relationship changes, exact x and y positions).

I split it this way because the two halves are good at different things. The script is cheap and gives the same answer every time, so nothing on the checklist gets skipped. The model is good at reading intent: a FILTER over a whole table is fine when it compares two columns in the same row, and a script can't know that. Every rule has a note in the skill's `references/rules.md` explaining why it matters and what the fix usually looks like.

The scripts only use the Python standard library (3.10 or later), and they never change your files. The skills only edit files when you ask them to.

## Does the skill make a difference?

I ran each test case twice on the same model (Claude Sonnet, through Claude Code), once with the skill and once without, and graded both reviews against the same checks.

| Skill | Case | With skill | Without skill |
|---|---|---|---|
| dax-review | broken Bramble measures | 6/6 | 6/6 |
| dax-review | clean taxi measures | 3/3 | 3/3 |
| star-schema-review | broken Bramble model | 5/5 | 5/5 |
| star-schema-review | clean hotel model | 3/3 | 3/3 |
| report-layout-check | messy Bramble page | 5/5 | 4/5 |
| report-layout-check | clean taxi report | 3/3 | 2/3 |
| Total | | 25/25 | 23/25 |

To be honest about it, the gap is small. A good model already finds most planted problems when it reads the TMDL carefully. In these runs the difference was on the report checks: without the skill, the model never mentioned alt text on either page. The other thing I noticed is that the DAX and model reviews written with the skill also listed the findings they had checked and decided to leave alone, with the reason. None of the reviews without the skill did that, and it's the part that tells you the reviewer actually looked.

I'd expect the skill to matter more on bigger models with hundreds of measures, where reading every line isn't realistic and the checker's list is what keeps the review complete, and on smaller, cheaper models. Six cases is a small test, so I'm not claiming more than the table shows.

The recorded runs, with the review each one wrote, are in [results/](results/). The checks that score them are in each case's `checks.json`, and [tools/grade_runs.py](tools/grade_runs.py) does the grading.

## Install

Copy the skill folders you want into your agent's skills folder. For Claude Code that's `~/.claude/skills/` for all projects, or `.claude/skills/` inside one project:

```
cp -r skills/dax-review skills/star-schema-review skills/report-layout-check ~/.claude/skills/
```

Then ask in plain words, for example "review the DAX in Sales.SemanticModel" or "this report page looks messy, what should I move?". The descriptions are written so the agent picks the right skill without being told its name.

You can also run the checkers on their own:

```
python skills/dax-review/scripts/dax_lint.py "examples/bramble-sales/Bramble Sales.SemanticModel"
python skills/star-schema-review/scripts/model_check.py "examples/bramble-sales/Bramble Sales.SemanticModel"
python skills/report-layout-check/scripts/layout_check.py "examples/bramble-sales/Bramble Sales.Report"
```

Add `--format json` for machine-readable output, or `--fail-on warning` to use one as a gate in a pipeline.

## Examples

- `examples/bramble-sales` is a made-up outdoor retailer, broken on purpose. Every rule fires at least once.
- `examples/nyc-taxi` and `examples/hotel-bookings` are copies of the models from my [NYC taxi](https://github.com/AvengedSam/Uber_Data_Analytics) and [hotel bookings](https://github.com/AvengedSam/Hotel-Booking-Analytics) projects. They are the clean cases: a good review of these should be short.

## Tests and evals

- `tests/` runs each checker against the examples: every planted problem has to be found, and the clean models have to come back with no errors or warnings.
- Each skill has an `evals/` folder with two cases, one messy and one clean, in the folder layout `claude plugin eval` reads. If you have Claude Code you can re-run them with your own model from inside a skill folder: `claude plugin eval . --scaffold --allow-tools Write,Edit,Bash`.
- CI runs the tests and re-grades the recorded runs, so the numbers above can't drift from the files.

## Licence

MIT. The rules are general Power BI practice; where they overlap with Microsoft's [Best Practice Analyzer rules](https://github.com/microsoft/Analysis-Services/tree/master/BestPracticeRules), I used the same reasoning and my own wording.
