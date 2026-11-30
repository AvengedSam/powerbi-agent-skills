# Layout review: Bramble Sales

The Sales Overview page (1280 x 720) has six slicers across the top, three KPI cards, a monthly sales column chart beside a sales trend line, and a bottom row with a Stores table, a "Sales by colour" pie and a small bar chart. The mess comes from the bottom row: the pie chart sits on top of the Stores table, and the table runs off the bottom of the page. After that it is a pile of small misalignments: gaps of 3, 10 and 13 px, and edges 2 to 3 px out.

## Fix first

| Page | Visual | Problem | Fix |
|---|---|---|---|
| Sales Overview | Stores table | Ends at y 740 on a 720 px page, so the bottom rows are cut off. It also sits under the pie chart. | Set width 600, height 230 (x 20, y 470), so it ends at x 620 and y 700. |
| Sales Overview | Sales by colour (pie) | Overlaps the Stores table by 21,600 px² (x 600 to 720, y 470 to 650) and the monthly sales column chart by 300 px². | Move to x 630, y 470 and make it 300 x 200. It then clears the table, the column chart and the footnote. |
| Sales Overview | Monthly sales column chart | Bottom edge (y 460) is overlapped by the pie, and only 3 px separates it from the line chart (ends x 630, line starts x 633). | Set width 605 so it ends at x 625. Set height 220 (unchanged). |
| Sales Overview | Tiny bar chart (120 x 90) | Too small for axis or data labels, and it floats at the far right edge. | Move to x 940, y 470 and make it 320 x 200. If it is only a single comparison, replace it with a card instead. |

## Accessibility

- No alt text on the monthly sales column chart, the pie chart or the tiny bar chart. Write what each shows, for example "Monthly sales, peaking in December". The Stores table has alt text; the other three charts do not.
- The column chart and the tiny bar chart still show their auto-generated field-name titles. Replace them with titles that say what the chart answers.
- The footnote text is 9 px. Raise it to 11 px (8 pt) or larger.
- The three KPI cards and six slicers have no alt text. This is a nice-to-have, since they read their values and headers aloud.

## Polish

- Third KPI card: change x from 443 to 440. The cards then sit at 20, 230 and 440 with a steady 10 px gutter (currently 10 px, then 13 px).
- Sales trend line: change y from 243 to 240 so it shares a top edge with the column chart, and make it 220 high to match. Keep x at 635 (it lines up with the fourth slicer, which is 635; it is 633 now) and set width 625 so it ends at x 1260, the same right margin as the slicers.
- Use one 10 px gutter everywhere, which the slicers already use. After the fixes above the gaps are 10 px between the column chart and line chart (625 to 635), the table and pie (620 to 630), and the pie and bar chart (930 to 940).
- The footnote text is 9 px. Raise it to 11 px (8 pt) or larger.
- The three KPI cards and six slicers have no alt text. This is a nice-to-have, since they read their values and headers aloud.

## Polish

- Third KPI card: change x from 443 to 440. The cards then sit at 20, 230 and 440 with a steady 10 px gutter (currently 10 px, then 13 px).
- Sales trend line: change y from 243 to 240 so it shares a top edge with the column chart, and make it 220 high to match. Keep x at 635 (it lines up with the fourth slicer, which is 635; it is 633 now) and set width 625 so it ends at x 1260, the same right margin as the slicers.
- Pick one gutter, 10 px, which the slicers and cards already use. With the fixes above, the chart row gap is 10 (625 to 635), and the bottom row gaps are 10 (table to pie, pie to bar chart). The row gaps are 10 too (cards end 220, charts start 240 is 20; the bottom row starts 470, 10 below the charts at 460, so consider moving the cards down to y 130 with height 100 to end at 230 and the charts to 240).
- The footnote (x 920, y 680) is clear of everything once the pie ends at y 670.

## Design notes

- Six slicers fill the top row, so the headline numbers start 130 px down the page. Keep the two or three used most (for example date, region, store), and move the rest to the filter pane. The cards could then move up and the whole page would gain room.
- The tiny bar chart has no clear job on this page. Decide what question it answers, or drop it.
- A pie chart for sales by colour is only readable with a handful of slices. If there are more than five or six colours, use a bar chart sorted by value.
