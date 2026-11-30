# Report review: Bramble Sales (Sales Overview page)

The Sales Overview page has three headline cards, a row of six slicers, a monthly column chart, a sales trend line, a stores table, a colour pie and a small bar chart. It looks messy for two reasons. The lower half is physically colliding: the pie chart sits on top of both the stores table and the monthly chart, and the table runs off the bottom of the page. The rest is spacing that is slightly off everywhere (3 px steps, gaps of 10, 13 and 250 px), so nothing reads as a grid.

## Fix first

| Page | Visual | Problem | Fix |
|---|---|---|---|
| Sales Overview | Stores (table) | Starts at y 470 and is 270 high, so it ends at 740 on a 720 px page. The bottom rows are cut off. It also has "Show items with no data" on, which slows it down. | Set height so it ends inside the page, e.g. y 476, height 194 (ends 670). Turn off "Show items with no data". |
| Sales Overview | Sales by colour (pie) | Overlaps the Stores table by 21,600 px² (x 600 to 720, y 470 to 650) and the monthly chart by 300 px² (x 600 to 630, y 450 to 460). | Move it to x 736, y 476, 300 x 194, so it sits to the right of the table with a 16 px gap. |
| Sales Overview | Sales by month (column chart) and Sales trend (line) | Tops are 240 and 243, and the trend's left edge (633) is 2 px off the slicer above it (635). | Put both at y 240. Make them two equal halves: x 20 and x 648, width 612 each, height 220, giving a 16 px gap. |
| Sales Overview | Row of six slicers | The row is x 20 to 1240, but everything else reaches 1260, so the right margin is 40 against 20 on the left. Six slicers is a lot to scan before the numbers. | Keep two or three (the ones people actually use) and move the rest into the filter pane. If you keep all six, use width 198 with a 10 px gutter so the row ends at 1260. |

## Accessibility

- Alt text is missing on the monthly column chart, the Sales by colour pie and the small bar chart. Suggested wording: "Monthly sales for the year", "Share of sales by colour, red vs green", and so on for the bar. The cards and slicers are lower priority, because they read their values aloud.
- The footnote text is #B5B5B5 on white (2.1:1) at 9 px. Use #6B6B6B (about 5.3:1) and raise it to 11 px or more.
- The pie uses #3BB143 (green) and #E03C31 (red) together. About one man in twelve can't tell these apart. Switch to blue and orange, or label the slices directly.
- The monthly column chart shows more than one series with the legend off. Turn the legend on, or label the series directly.
- No tab order is set. Set it in the Selection pane to run from the title, then slicers, then cards, charts and table.

## Navigation and hygiene

- The Store details page (drillthrough) is visible as a normal page and has no Back button. Hide it and add a Back action button.
- The Store details table uses Store[StoreManager], which the model no longer has, so it will show an error. Rebind it to the renamed field.
- The Old draft page has 16 visuals and is hidden with nothing linking to it. Delete it, or link it if you still need it.
- The Region slicer sits in different places on different pages. Keep it in one spot.
- Pages use different sizes (Store details is 1280 x 900). Make it 1280 x 720.
- The pie's red and green are typed into the visual. Put them in the theme.
- Custom visual ChicletSlicer is registered but not used, so remove it.
- One report-level measure on Sales should be moved into the model.

## Polish

Proposed grid for the page: 20 px margin on all sides, 16 px gutter.

- Title: leave at x 20, y 10.
- Cards: 200 x 90 at y 130, x 20, 236 and 452 (currently 20, 230 and 443, so gaps of 10 and 13).
- Row 2: y 240, 220 high, x 20 and 648, 612 wide (as above).
- Row 3: y 476, 194 high. Table x 20, width 700. Pie x 736, width 300. Small bar x 1052, width 208, ending at 1260. At 120 x 90 it is too small for its labels to show.
- Footnote at x 920, y 680 already ends at 1260, which is correct. It stays clear of row 3 because that row now ends at 670.
- Sales by month and the tiny bar chart still have the auto-generated titles (the field names). Write titles that say what each chart answers, and set a sort order on the charts and the table.

## Design notes

- The three cards sit at y 130, below a full row of slicers, so the most important numbers aren't top left. Putting the slicers in the filter pane would let the cards move up to y 60.
- The page is trying to answer several questions: monthly sales, trend, stores, and colours. The pie and the tiny bar chart add the least. If you need space, drop or merge them, then give the table the room back.
