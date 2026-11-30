# Report layout rules

What each rule in `layout_check.py` looks for and why. Data visuals are everything except shapes, text boxes, images, buttons and page or bookmark navigators. A visual drawn completely inside another data visual counts as part of it.

| Rule | Severity | Looks for |
|---|---|---|
| LAY001 | warning | two data visuals partly overlapping |
| LAY002 | error | a visual that runs off the page |
| LAY003 | info | left or top edges 1 to 4 px apart |
| LAY004 | info | gaps between side-by-side visuals that vary by more than 8 px |
| LAY005 | warning / info | no alt text (info for cards and slicers) |
| LAY006 | info | a chart or table showing its auto-generated title |
| LAY007 | warning | more than 15 visuals on a page (slicers not counted) |
| LAY008 | info | more than 4 slicers on a page |
| LAY009 | warning | a chart or table smaller than 200 x 150 px |
| LAY010 | info | text box text smaller than 11 px |

## LAY001 Overlap

When two visuals overlap, one hides part of the other and clicks land on the wrong one. If the overlap is deliberate (a label laid over a chart), give the top visual a transparent background and check the result in the service as well as Desktop.

## LAY002 Off the page

Anything past the page edge is cut off when the report is viewed, and Desktop doesn't always make it obvious. Shrink or move the visual so it ends at or inside the page size in page.json.

## LAY003 Near-miss alignment

Edges a few pixels apart were meant to line up. People notice the step even when they can't say why the page looks untidy. Snap both to the same value.

## LAY004 Uneven gaps

Gutters of 10, 13 and 24 px on one page make it look assembled rather than designed. Pick one gutter and one outer margin.

## LAY005 Alt text

Screen readers announce a chart with no alt text as its type and nothing else. Say what the visual shows, and the main point if it has one: "Monthly sales, peaking in December".

## LAY006 Default titles

The automatic title is built from field names ("Total Sales by Month"). A written title can say what the chart answers ("Sales peak in December every year").

## LAY007 Too many visuals

Every visual is a query and something to read. Past about 15 the page gets slow and nobody knows where to look. Split it, or replace small charts with a table.

## LAY008 Too many slicers

A row of six slicers pushes the content down and most of them are rarely used. Keep the few that matter and put the rest in the filter pane.

## LAY009 Cramped charts

Below about 200 x 150 px, axis and data labels get dropped or overlap. Make the chart bigger or turn it into a card.

## LAY010 Small text

11 px (8 pt) is about the smallest text that reads comfortably on a laptop at 100% zoom.
