---
name: dax-review
description: Reviews the DAX in a Power BI semantic model saved as TMDL (a .pbip project or a .SemanticModel folder) and writes a prioritised list of fixes with corrected DAX. Use it whenever someone asks to review, audit, tidy, speed up or explain the measures in a model, asks why a measure shows wrong totals, blanks or errors, wants measures checked before publishing, or shares a SemanticModel folder or .tmdl files, even if they never say "review".
---

# DAX review

A reviewer with a checklist misses less than one without, so this skill gives you a checklist that runs itself (`scripts/dax_lint.py`) and leaves the judgement to you. The script finds patterns. It doesn't know what the measure is for, so every finding needs a look before it goes in the review.

## Steps

1. **Find the model.** You want the folder that has `definition/tables/*.tmdl` inside it. If the user points at a `.pbip` file, the model is the `*.SemanticModel` folder next to it.

2. **Run the checker** (Python 3.10 or later, nothing to install):

   ```
   python scripts/dax_lint.py "<path to the SemanticModel folder>" --format json
   ```

   Rule IDs (DAX001 and so on) are explained in `references/rules.md`, with the reason behind each rule and the usual fix. Read the entries for the rules that fired.

3. **Open each flagged measure in its .tmdl file and read it in full** before deciding anything. Some findings are fine in context:
   - FILTER over a whole table is the right tool when the condition compares two columns of the same row (ship date minus order date, for example). Say so and move on, or suggest a calculated column if it runs on a big fact table.
   - Division by a number literal is already skipped by the script, but division by something that can never be zero (a COUNTROWS of a calendar, say) is also fine.
   - Measures that return text or colours don't need a format string.

4. **Look for what the script can't see.** Ratios that are summed instead of divided at the total level, ALL or REMOVEFILTERS that make a measure ignore slicers the user expects it to respect, time intelligence that needs a contiguous date range, and names that a business user would misread. These are usually the findings people thank you for.

5. **Write the review** in the format below. For every real problem show the current DAX and a corrected version. Keep the measure name, display folder and format string unless one of those is the problem.

6. **Only change files if the user asks you to apply the fixes.** Then edit just the expression lines in the .tmdl file, keep the tab indentation exactly as it is (TMDL is indentation-sensitive), and run the checker again to show the finding is gone.

## Review format

~~~markdown
# DAX review: <model name>

<Two or three sentences: how many measures you checked and the main problems, in plain words.>

## Fix first

| Measure | Problem | What goes wrong for the user |
|---|---|---|

### [Measure name]
Current:
```dax
...
```
Suggested:
```dax
...
```
<One line on what changes.>

## Worth tidying

- <descriptions, format strings, REMOVEFILTERS, naming>

## Flagged by the script but fine

- <finding, and why you left it>
~~~

Leave out sections that would be empty. If nothing needs fixing, say that in the first paragraph and keep the review short. A clean model deserves a short answer, not a padded one.

## Writing the corrected DAX

- Use variables for anything computed more than once. It reads better and the engine evaluates it once.
- `DIVIDE(numerator, denominator)` for any division whose denominator can be zero or blank.
- Filter columns, not tables: `CALCULATE([Total Sales], Product[Colour] = "Red")`, wrapped in `KEEPFILTERS` when the user's own filter on that column should still apply.
- Reference measures without a table name (`[Total Sales]`) and columns always with one (`Sales[Quantity]`).
- Time intelligence (`TOTALYTD`, `SAMEPERIODLASTYEAR` and so on) takes the date column of the marked date table, never a date column on the fact.
