---
name: report-layout-check
description: Checks the pages of a Power BI report saved as PBIR (the .Report folder of a .pbip project) for layout and accessibility problems, including overlapping or off-page visuals, edges that nearly line up, uneven gaps, cramped charts, too many visuals or slicers, missing alt text, default titles and small text, and suggests exact position fixes. Use it whenever someone asks to tidy, align, polish or QA a report page, asks why a page looks messy, wants an accessibility check, is about to publish a report, or shares a .Report folder or visual.json files, even if they just say "does this page look ok?".
---

# Report layout check

Messy pages are rarely one big mistake. They are ten small ones: a chart 3 px lower than its neighbour, gutters of 10, 13 and 24 px, a table hanging off the bottom of the page. `scripts/layout_check.py` finds those from the saved PBIR files. You turn them into a short list of fixes with exact numbers, and add the judgement calls the script can't make.

## Steps

1. **Find the report.** The `.Report` folder of a `.pbip` project, with `definition/pages/<page>/visuals/<visual>/visual.json` inside it.

2. **Run the checker** (Python 3.10 or later, nothing to install):

   ```
   python scripts/layout_check.py "<path to the .Report folder>" --format json
   ```

   Rule IDs (LAY001 and so on) are explained in `references/rules.md`.

3. **Read the visual.json files for the flagged visuals.** Shapes, text boxes, images, buttons and navigators count as decoration, so a chart sitting on a background shape is not an overlap. A small visual drawn inside a bigger one (a chip on a card) is treated as part of it. Still check that layering is intentional: if the higher visual has no background, the lower one shows through.

4. **Work out the fix with real numbers.** Find the grid the page is meant to follow (the most common left edges, widths and gutters) and propose positions that match it, for example "move Sales trend from y 243 to 240" or "make the table 250 px high so it ends at 720". Don't redesign the page unless the user asks.

5. **Add what the script can't judge:** whether the most important number is top left, whether the page answers one question or five, colours that clash or carry no meaning, and charts that are the wrong type for the data (a pie with fifteen slices, a line chart over categories with no order).

6. **Write the review** in the format below. Only edit visual.json files if the user asks, and then change `position` values only, keep the JSON valid, and run the checker again.

## Review format

~~~markdown
# Layout review: <report name>

<Two or three sentences per page checked: what the page shows and its biggest layout problems.>

## Fix first

| Page | Visual | Problem | Fix |
|---|---|---|---|

## Accessibility

- <alt text, titles, small text, colour-only meaning>

## Polish

- <alignment and spacing tweaks with exact numbers>

## Design notes

- <judgement calls from step 5, if any>
~~~

Leave out empty sections. If the page is clean, say so and stop.

## Good defaults to suggest

- One gutter for the whole page (16 or 24 px is common) and the same outer margin on all sides.
- Visuals in a row share a top edge and a height; visuals in a column share a left edge and a width.
- At most about 15 visuals and three or four slicers on a page; move the rest to the filter pane or another page.
- Alt text on every chart and table that says what it shows, not what type it is. Cards and slicers read their values and headers aloud, so alt text there is a nice-to-have.
- Text at 11 px (8 pt) or larger.
