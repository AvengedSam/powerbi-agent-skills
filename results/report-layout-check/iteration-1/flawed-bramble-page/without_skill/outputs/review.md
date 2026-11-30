# Sales Overview page: why it looks messy, and what to move

I read the page layout for Sales Overview (1280 x 720) and compared every visual's position. The mess comes from a handful of specific things, not from the design as a whole. I haven't changed the report.

## What's wrong

1. **The table runs off the page.** `storeTable` is at y 470 with height 270, so it ends at y 740. The page is only 720 tall, so its bottom 20px is cut off.
2. **The pie overlaps two visuals.** `colourPie` (x 600-900, y 450-650) sits on top of `salesByMonth` (it overlaps the chart's bottom-right corner by 10px vertically and 30px horizontally) and on top of `storeTable` (the table's right 120px, x 600-720). This is the biggest cause of the cluttered feel.
3. **The two middle charts don't line up.** `salesByMonth` starts at y 240 and is 220 tall. `salesTrend` starts at y 243 and is only 200 tall. So their tops are 3px off and their bottoms are 17px off. Their gap is 3px, but everything else on the page uses about 10px. Together they look jammed together and not aligned.
4. **The cards are unevenly spaced, and there's a big hole beside them.** The gaps between the cards are 10px and 13px (`card3` is at x 443, not 440). The three cards stop at x 643, which leaves the right half of that row (x 643-1240) empty.
5. **`tinyBar` is stranded.** It's a 120 x 90 bar chart at x 1150, y 480, tucked in the bottom-right corner with no alignment to anything. It's too small to read, and it ends at x 1270, only 10px from the page edge while everything else keeps a 20px margin.
6. **Inconsistent right edges.** Slicers end at x 1240, `salesTrend` at 1263, `tinyBar` at 1270, the footnote at 1260. The left edge is a clean 20px. The right edge should be one line.
7. **Dead space in the lower middle/right.** Between the pie and the footnote (x 900-1150, y 450-680) there's nothing, while other areas are overlapping. The space is poorly used.
8. **Vertical rhythm is irregular.** Gaps between rows are 14px (slicers to cards), 20px (cards to charts), then charts to the lower row are anywhere from 7px to 27px.

Things that are fine: z-order is sensible (title lowest, slicers above, footnote on top), the six slicers are evenly spaced at 10px, and the title position is OK.

## What to move

Use a 20px left/right margin (content spans x 20-1260) and a consistent gap of 8px horizontally and about 12px vertically.

| Visual | Now (x, y, w x h) | Move to (x, y, w x h) |
|---|---|---|
| title | 20, 10, 600 x 40 | leave |
| slicer0-5 | y 60, w 195, x 20 + 205 steps | y 60, w 200, h 56, x = 20, 228, 436, 644, 852, 1060 (ends at 1260) |
| card1 | 20, 130, 200 x 90 | 20, 128, 408 x 90 |
| card2 | 230, 130, 200 x 90 | 436, 128, 408 x 90 |
| card3 | 443, 130, 200 x 90 | 852, 128, 408 x 90 |
| salesByMonth | 20, 240, 610 x 220 | 20, 230, 616 x 220 |
| salesTrend | 633, 243, 630 x 200 | 644, 230, 616 x 220 |
| storeTable | 20, 470, 700 x 270 | 20, 462, 620 x 220 (ends y 682, inside the page) |
| colourPie | 600, 450, 300 x 200 | 648, 462, 300 x 220 (no longer overlaps anything) |
| tinyBar | 1150, 480, 120 x 90 | 956, 462, 304 x 220 (big enough to read, right edge at 1260) |
| footnote | 920, 680, 340 x 30 | 920, 690, 340 x 24 (clear of the row above, ends y 714) |

If you'd rather keep the card sizes as they are (200 wide), then at least set them to x 20, 230, 440 so the gaps are even, and move `tinyBar` or another visual into the empty space to their right.

## Things for you to decide

- Is `tinyBar` (sales by region) meant to be a small supporting visual? I enlarged it because at 120 x 90 it's hard to read. If it should stay small, tell me where it belongs and I'll rework the lower row.
- I used my own spacing (8px / 12px, 20px margin) because I don't know of a Bramble spacing standard. If there's one, send it and I'll redo the numbers.
- Do you want me to apply these positions to the report?
