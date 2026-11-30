---
name: star-schema-review
description: Reviews the design of a Power BI semantic model saved as TMDL (a .pbip project or a .SemanticModel folder) against star-schema practice, covering relationships, keys, the date table, where measures and calculated columns live, and what report users can see. Use it whenever someone asks for a model review or design check, asks whether their model is a proper star schema, has totals that double count or filters that behave oddly, is about to publish or hand over a model, or shares a SemanticModel folder, relationships.tmdl or a model diagram, even if they only ask "is this ok?".
---

# Star schema review

Most report problems that look like DAX problems are model problems: a relationship pointing the wrong way, a missing date table, a many-to-many nobody meant. This skill checks the model's shape first with `scripts/model_check.py`, then you decide what matters for this model and what to change.

## Steps

1. **Find the model.** The folder with `definition/tables/*.tmdl` and `definition/relationships.tmdl`. For a `.pbip` file, it's the `*.SemanticModel` folder next to it.

2. **Run the checker** (Python 3.10 or later, nothing to install):

   ```
   python scripts/model_check.py "<path to the SemanticModel folder>" --format json
   ```

   It lists the tables it takes to be facts and dimensions, then findings with rule IDs (MOD001 and so on). `references/rules.md` explains each rule and the usual fix.

3. **Check its reading of the model.** The script calls a table a fact if it sits on the many side of a relationship. Look at the table names, the columns and the measures and say whether you agree. A factless fact, a bridge table or a dimension that has been snowflaked can all fool it.

4. **Read `relationships.tmdl` and the table files for anything flagged,** and look for what the script can't see:
   - Facts at different grains (daily sales and monthly targets) joined straight to each other or to the wrong level of a dimension.
   - Role-playing dimensions (order date and ship date) handled with inactive relationships, and whether the measures that need them use USERELATIONSHIP.
   - Descriptive text sitting on the fact that belongs in a dimension, or a dimension so wide it should be split.
   - Columns users will look for that aren't there (month names without a sort order, for example).

5. **Write the review** in the format below. For each change, say what to do in the model (Power Query step, relationship setting, column property) and what it fixes for the people using the reports.

6. **Only change files if the user asks.** Relationship and column property changes are safe to script in TMDL. Anything that changes a table's columns or source query needs a refresh to test, so say that.

## Review format

~~~markdown
# Model review: <model name>

<Two or three sentences: what the model is for as far as you can tell, its shape (facts, dimensions), and the main problems.>

## Model shape

<A small mermaid erDiagram of the tables and relationships as they are now. Keep it to the tables that matter.>

## Fix first

| Change | Why | Effort |
|---|---|---|

<A short paragraph per change if the table cell isn't enough.>

## Worth doing

- <smaller improvements>

## Flagged by the script but fine

- <finding, and why it's fine here>
~~~

Leave out empty sections. If the model is in good shape, say so up front and keep it short.

## What good looks like

- Each fact table at one clear grain, with whole-number keys to its dimensions, all relationships one-to-many and single direction from the dimension to the fact.
- One calendar table, marked as the date table, with every date on the fact joined to it (active for the main date, inactive plus USERELATIONSHIP for the others). Auto date/time off.
- Keys and fact columns hidden. People build reports from dimension attributes and explicit measures.
- Measures on the fact or in a measures table, each with a format string and a description.
- Calculated columns pushed back to the source query wherever the logic allows.
