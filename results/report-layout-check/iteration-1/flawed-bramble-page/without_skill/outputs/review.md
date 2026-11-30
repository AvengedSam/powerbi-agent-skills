I read the position of every visual on the Sales Overview page (1280 x 720). The mess comes from the layout, not the content. There are three things that actually break it, then several smaller misalignments that make it look unplanned. I haven't changed anything.

## What is actually broken

1. **The store table runs off the page.** `storeTable` sits at y=470 and is 270 tall, so it ends at y=740. The page is only 720 tall, so the bottom 20px is cut off in FitToPage.
2. **Visuals overlap each other.**
   - `colourPie` (x600-900, y450-650) sits on top of the right end of `storeTable` (x20-720). The two overlap in a 120px-wide strip.
   - `colourPie` also overlaps the bottom-right corner of `salesByMonth` (x20-630, y240-460) by about 30 x 10px.
3. **`tinyBar` is stranded and too small.** It is 120 x 90 at x1150-1270, so it ends 10px past the right margin used everywhere else (1260). It's a region bar chart too small to read, and it floats alone in the empty space to the right of the pie.

## Why it feels messy (alignment and spacing)

- **Cards have uneven gaps.** Card 1 ends at 220 and card 2 starts at 230, a 10px gap. Card 2 ends at 430 and card 3 starts at 443, a 13px gap. The three cards only span x20-643, which lines up with nothing above or below them.
- **The two charts under the cards don't line up with each other.** `salesByMonth` is at y=240 and 220 tall. `salesTrend` is at y=243 and 200 tall, so the tops are off by 3px and the bottoms are 17px apart. They are only 3px apart horizontally (630 to 633), so they nearly touch.
- **The right edge changes.** The slicers end at 1240, the trend chart ends at 1263, `tinyBar` ends at 1270, and the footnote ends at 1260. The left edge is a consistent 20, but there is no consistent right edge.
- **Vertical gaps vary.** Title to slicers is 10px, slicers to cards is 14px, cards to charts is 20px, and the charts to the table are 10px. Spacing should be one value throughout.
- **The slicer row is crowded.** Six slicers (Region, Store, Year, Month, Colour, Customer) take up a full row at 195 wide with 10px gaps. Their column edges (20, 225, 430...) do not match the card edges below, so nothing lines up down the page.
- **The bottom area has no structure.** A 700-wide table, a 300-wide pie and a 120-wide bar are three different sizes with three different top edges (470, 450, 480).
- **The footnote** at y680-710 is fine in itself, but it overlaps the zone where the table runs past the page bottom, so check it after the table is fixed.

## What to move

Use a 20px margin all round, so content spans x20-1260 (1240 wide), and one 16px gap between everything.

| Visual | Now | Move to |
|---|---|---|
| title | 20,10, 600x40 | leave |
| slicers (6) | y60, 195 wide, 10px gaps | y60, h56, 6 x 195 with 14px gaps so they run exactly 20-1260 (195*6 + 14*5 = 1240) |
| card1 / card2 / card3 | x20 / 230 / 443, y130 | y132, 3 equal cards with 16px gaps, e.g. 20 / 316 / 612 at 296 wide, h90 (or leave them left and give the free space to a 4th card) |
| salesByMonth | 20,240, 610x220 | 20,238, 612x220 |
| salesTrend | 633,243, 630x200 | 644,238, 616x220 (same top and height as salesByMonth, 16px gap, ends at 1260) |
| storeTable | 20,470, 700x270 | 20,490, 612x210 so it ends at 700 and fits on the page |
| colourPie | 600,450, 300x200 | 648,490, 300x210 (clear of the table and the column chart) |
| tinyBar | 1150,480, 120x90 | 964,490, 296x210, or delete it if the region split isn't needed (it is too small to read at 120 wide) |
| footnote | 920,680, 340x30 | 20,700, 1240x16 along the bottom, or leave at the right and make sure nothing overlaps it |

The end result is four clean rows: title, filters, KPI cards, then two charts side by side, then a bottom row of table, pie and bar, with the footnote below it. Everything shares the same left and right edges and the same gap.

## Smaller points

- The cards show Total Sales, Margin % and Sales Target, and the line chart shows Sales YTD. Once cards are the same width, it's worth putting them in the order Sales, Target, Margin % so the target sits next to the sales number it relates to.
- The pie of sales by colour is a hard chart to read with many slices. A sorted bar would be easier, if you want to go further.
- I haven't checked colours or fonts in detail, so this review is about position and size only.

## Questions for you

- Do you want the pie and the small bar both kept? If one goes, the bottom row is simpler (table 60%, chart 40%).
- Do you want me to apply these positions to the report?
