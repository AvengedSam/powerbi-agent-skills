# Report check rules

What each rule in `layout_check.py` looks for and why. Data visuals are everything except shapes, text boxes, images, buttons and page or bookmark navigators. A visual drawn completely inside another data visual counts as part of it.

Where a rule comes from somewhere specific, it says so. The main sources are Microsoft's [report accessibility checklist](https://learn.microsoft.com/power-bi/create-reports/desktop-accessibility-creating-reports#report-accessibility-checklist), and the report rules in [PBI Inspector](https://github.com/NatVanG/PBI-Inspector) and Microsoft's [semantic-link-labs](https://github.com/microsoft/semantic-link-labs). The thresholds are mine unless noted.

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
| LAY011 | warning | text below WCAG contrast against what's behind it |
| LAY012 | info | tab order not set, or not following the page |
| LAY013 | info | red and green in the same visual |
| LAY014 | info | a chart or table with no sort order set |
| LAY015 | warning | a tooltip or drillthrough page left visible |
| LAY016 | warning | a drillthrough page with no Back button |
| LAY017 | info | a hidden page nothing links to |
| LAY018 | info | the same slicer in different places on different pages |
| LAY019 | warning | several series with the legend turned off |
| LAY020 | info | more than 6 fields in a chart, or 12 in a table |
| LAY021 | info | a page taller than 16:9, or pages of different sizes |
| LAY022 | error | a visual using a field that isn't in the semantic model |
| LAY023 | warning | "Show items with no data" switched on |
| LAY024 | info | chart colours that aren't in the report theme |
| LAY025 | info | a custom visual registered but not used |
| LAY026 | info | measures defined in the report instead of the model |

## Layout

### LAY001 Overlap

When two visuals overlap, one hides part of the other and clicks land on the wrong one. If the overlap is deliberate (a label laid over a chart), give the top visual a transparent background and check it in the service as well as Desktop.

### LAY002 Off the page

Anything past the page edge is cut off for viewers, and Desktop doesn't always make it obvious. Shrink or move the visual so it ends inside the page size in page.json.

### LAY003 Near-miss alignment

Edges a few pixels apart were meant to line up. People notice the step even when they can't say why the page looks untidy. Snap both to the same value.

### LAY004 Uneven gaps

Gutters of 10, 13 and 24 px on one page make it look assembled rather than designed. Pick one gutter and one outer margin.

### LAY009 Cramped charts

Below about 200 x 150 px, axis and data labels get dropped or overlap. Make the chart bigger or turn it into a card.

### LAY021 Tall or mixed page sizes

A page taller than 16:9 makes people scroll, and Power BI pages are meant to be read in one view (PBI Inspector and semantic-link-labs both flag this). Pages of different sizes make the layout jump when you switch pages.

## Clutter and performance

### LAY007 Too many visuals

Every visual is a query and something to read. Past about 15 the page gets slow and nobody knows where to look. PBI Inspector's default limit is 20; I use 15 because cards add up fast.

### LAY008 Too many slicers

A row of six slicers pushes the content down and most of them are rarely used. Keep the few that matter and put the rest in the filter pane.

### LAY020 Too many fields in one visual

Each field widens the query behind the visual and makes it harder to read. PBI Inspector's default is 6 fields per visual. Tables naturally carry more, so I allow 12 there.

### LAY023 Show items with no data

This setting makes Power BI combine every value of the grouped columns, even the ones with no data, which slows the visual down quickly as columns are added. Both PBI Inspector and semantic-link-labs flag it. Turn it off unless the empty rows are the point.

### LAY025 Unused custom visuals

A custom visual registered in report.json loads with the report even when no visual uses it. Remove it.

## Accessibility

### LAY005 Alt text

Screen readers announce a chart with no alt text as its type and nothing else. Say what the visual shows, and the main point if it has one: "Monthly sales, peaking in December". Microsoft's checklist asks for alt text on every non-decorative visual.

### LAY006 Default titles

The automatic title is built from field names ("Total Sales by Month"). A written title can say what the chart answers ("Sales peak in December every year"). Microsoft's checklist also asks to avoid jargon and acronyms in titles.

### LAY010 Small text

11 px (8 pt) is about the smallest text that reads comfortably on a laptop at 100% zoom.

### LAY011 Text contrast

WCAG 2.1 (success criterion 1.4.3) asks for a contrast ratio of at least 4.5:1 between text and its background, or 3:1 for large text (24 px, or 18.66 px bold). Microsoft's checklist uses the same numbers. The script works out the background from the text box's own fill, then the shape or card directly behind it, then the page background from page.json or the theme. Light grey captions on a light canvas are the usual failure.

### LAY012 Tab order

Keyboard and screen reader users move through visuals in tab order. If it isn't set, or jumps around the page, the page reads in a confusing order. Microsoft's checklist asks you to set it to match the way people read the page. Take decorative shapes and images out of the tab order in the Selection pane while you're there; the saved files don't record that setting, so the script can't check it.

### LAY013 Red and green together

Red-green colour blindness affects about one man in twelve. Microsoft's checklist lists green and red first among the pairs to avoid in one chart. Use a different pair (blue and orange works), or add labels or icons so colour isn't the only signal.

### LAY014 No sort order

Microsoft's checklist asks whether you set the sort order of each visual on purpose, because the accessible Show Data table uses the same order. Sort by the measure, or by an order that means something (months, priority).

## Navigation

### LAY015 Visible tooltip and drillthrough pages

A tooltip page opened as a normal page shows a fragment. A drillthrough page opened directly shows unfiltered data, which looks like a wrong total. Hide both (PBI Inspector has the same rule).

### LAY016 No Back button on a drillthrough page

Desktop adds a back arrow in some setups, but people miss it, and in an embedded report it may not be there at all. Add an action button with the Back action.

### LAY017 Hidden page with no way in

A hidden page that no button or bookmark points to can't be reached by viewers. Either link it or delete it if it's an old draft.

### LAY018 Slicers that move

Microsoft's checklist asks for slicers to be consistent across pages: same font, colours and position. When the same slicer sits somewhere else on each page, people have to look for it every time.

### LAY019 Legend off with several series

Two lines or two sets of bars with no legend leave readers guessing which is which. Turn the legend on, or label the series directly.

## Hygiene

### LAY022 Missing fields

When a column or measure is renamed or deleted in the model, visuals that used it show an error. The script reads the table, column and measure names from the semantic model the report points at (`definition.pbir`), plus any report-level measures, and lists fields the visuals use that don't exist. semantic-link-labs has the same rule.

### LAY024 Off-theme colours

Colours typed straight into a chart don't change when the theme changes, so one chart ends up a slightly different blue from the rest. Put the colour in the theme's data colours and use that (PBI Inspector checks this for charts). Cards and tables are left out because accent colours there are often deliberate.

### LAY026 Report-level measures

Measures defined in the report (reportExtensions.json) can't be reused by other reports and miss whatever testing the model gets. semantic-link-labs flags them. Move them into the model.
