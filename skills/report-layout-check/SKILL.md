---
name: report-layout-check
description: Checks a Power BI report saved as PBIR (the .Report folder of a .pbip project) for layout, accessibility, navigation and hygiene problems, including overlapping or off-page visuals, near-miss alignment, uneven gaps, cramped or crowded pages, missing alt text, low text contrast, tab order, red and green together, drillthrough pages with no way back, hidden pages nobody can reach, visuals pointing at fields the model no longer has, and slow settings like show items with no data. Use it whenever someone asks to tidy, align, polish, QA or accessibility-check a report, asks why a page looks messy or a visual shows an error, is about to publish or hand over a report, or shares a .Report folder or visual.json files, even if they just say "does this look ok?".
---

# Report layout check

Messy reports are rarely one big mistake. They are ten small ones: a chart 3 px lower than its neighbour, gutters of 10, 13 and 24 px, a grey caption nobody can read, a drillthrough page with no way back, a visual still pointing at a column someone renamed. `scripts/layout_check.py` finds those from the saved PBIR files. You turn them into a short list of fixes with exact numbers, and add the judgement calls the script can't make.

## Steps

1. Find the report. The `.Report` folder of a `.pbip` project, with `definition/pages/<page>/visuals/<visual>/visual.json` inside it. If the semantic model folder sits next to it (the usual PBIP layout), the script also checks every field the visuals use against the model.

2. Run the checker (Python 3.10 or later, nothing to install):

   ```
   python scripts/layout_check.py "<path to the .Report folder>" --format json
   ```

   Rule IDs (LAY001 to LAY026) are explained in `references/rules.md`, with where each rule comes from. Read the entries for the rules that fired.

3. Read the visual.json files for the flagged visuals before judging. Things to keep in mind:
   - Shapes, text boxes, images, buttons and navigators count as decoration, so a chart on a background shape is not an overlap. A small visual drawn inside a bigger one (a chip on a card) is treated as part of it.
   - Contrast is worked out against the text box's own fill, then the shape or card behind it, then the page or theme background. If the real background is an image or a gradient, check it by eye.
   - The legend rule can't see titles. If the title already names the series colours ("Met (green) vs breached (red)"), say that it's covered, but suggest direct labels anyway.
   - Off-theme colours are sometimes deliberate (a status palette, say). Suggest moving them into the theme rather than removing them.

4. Work out fixes with real numbers. Find the grid the page is meant to follow (the most common left edges, widths and gutters) and propose positions that match it, for example "move Sales trend from y 243 to 240" or "make the table 250 px high so it ends at 720". For contrast, give a replacement colour and its ratio. Don't redesign the page unless the user asks.

5. Add what the script can't judge: whether the most important number is top left, whether the page answers one question or five, colours that carry no meaning, and charts that are the wrong type for the data (a pie with fifteen slices, a line chart over categories with no order).

6. Write the review in the format below. Only edit visual.json files if the user asks. Then change only what the fix needs (usually `position` values or one colour), keep the JSON valid, and run the checker again.

## Review format

~~~markdown
# Report review: <report name>

<Two or three sentences: what the report or page shows and its biggest problems.>

## Fix first

| Page | Visual | Problem | Fix |
|---|---|---|---|

## Accessibility

- <alt text, contrast with the replacement colour, tab order, red and green, small text>

## Navigation and hygiene

- <drillthrough and hidden pages, slicer positions, missing fields, show items with no data, theme colours, custom visuals, report-level measures>

## Polish

- <alignment and spacing tweaks with exact numbers>

## Design notes

- <judgement calls from step 5, if any>
~~~

Leave out empty sections. If the report is clean, say so and stop.

## Good defaults to suggest

- One gutter for the whole page (16 or 24 px is common) and the same outer margin on all sides.
- Visuals in a row share a top edge and a height; visuals in a column share a left edge and a width.
- At most about 15 visuals and three or four slicers on a page, and the same slicer in the same place on every page.
- Alt text on every chart and table that says what it shows. Cards and slicers read their values and headers aloud, so alt text there is a nice-to-have.
- Text at 11 px (8 pt) or larger, with at least 4.5:1 contrast against its background.
- Tooltip and drillthrough pages hidden, and every drillthrough page with a Back button.
- Colours in the theme, not typed into each visual, and never red against green as the only signal.
