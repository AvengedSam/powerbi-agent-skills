# NYC Taxi Trips: final layout check (4 pages)

**Verdict: the layout is clean. I found nothing that blocks sharing.** I checked the saved report definition, not a rendered view, so I did not see the pages on screen. Please look once in Desktop before you send it.

## What I checked
All four pages (Overview, When, Where, Money) are 1920 x 1080, Fit to page. I compared the position and size of every visual on every page.

- **Same skeleton on every page.** All four pages have the same 22 elements in the same places, so nothing jumps when you click between pages.
- **Sidebar (x 0 to 304).** It holds the logo, the "TAXI TRIPS" label with its subtitle, a divider, the page navigator and the data-source footer. All of it sits at identical coordinates on each page. The logo is centred in the sidebar.
- **Header and filters.** The page title and subtitle (x 344, 900 wide) end 4 px before the first slicer. The three slicers (200 x 80) have 16 px gaps and end at x 1880. The right edge of the content is therefore a clean 1880 on every page.
- **KPI cards.** Four cards, 366 x 136 each, with 24 px gaps. They span x 344 to 1880 exactly, and their height leaves 24 px before the charts.
- **Main grid.** Each page has two rows of two panels. The wide panels are 1088 x 372 and the narrow ones are 424 x 372. The gaps are 24 px horizontally and vertically. The outer margins are 28 px at the top and bottom, and the grid ends at y 1052.
- **No overlaps, no off-canvas visuals, no stray or hidden visuals.**
- **Text fit.** Titles, subtitles and the footer note are well inside their boxes. The "NYC" logo text box is 40 px tall, which is enough for 20 px text.
- **Chart titles.** Every chart and table has a visible, descriptive title. The longest one, "Card tip as a share of the fare, by pickup hour", sits in a wide panel.
- **Wide tables.** The 8-column table on Where has a 1088 px panel, and the 3-column tables sit in 424 px panels.
- **Navigator.** It is the same width as the sidebar and the same on all pages.
- **Slicers.** They are dropdowns with the same fields and sync group on every page, so they behave as one set of filters.

## Things worth a look (not blockers)
1. **Custom theme file is missing from the folder.** The report points to a custom theme, `NavyAmber-bed47ca2.json`, but there is no `StaticResources` folder next to the report. If this is the copy you will publish or hand over, the theme may not load and colours could fall back to the base theme. Most visuals have colours set directly, so the damage may be small. Please open the report in Desktop and confirm the theme shows under View > Themes.
2. **Keyboard / screen-reader order differs on When.** On Overview, Where and Money the order goes top-left, bottom-left, top-right, bottom-right (down the left column, then the right). On When it goes across the rows. Pick one order and apply it to all four pages. This changes tab order only and does not affect how the page looks.
3. **Footer note is small.** The "Data: NYC Taxi & Limousine Commission..." note is 11 px in pale blue on the dark sidebar. It is readable but at the lower end. It is the same on all pages, so this is a judgement call.

## What I could not check
I could not check how the pages look when rendered (clipped labels, axis crowding, label overlap in the donuts), nor whether the numbers are right. The slicers' 80 px height assumes the dropdown stays closed.
