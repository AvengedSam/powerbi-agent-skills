# DAX review: Bramble Sales

I checked all 11 DAX objects (10 measures and the Spend Rank calculated column) and read each flagged one in full. Finance's two complaints trace to different things. **YTD is wrong because of how the date table is set up, and that is the first fix.** Margin % is a different story: its arithmetic is correct at every level, so I can't point to a DAX bug that produces a wrong number. What it does have is no protection against a zero or blank denominator, and a few other measures (Average Price in particular) can show misleading values. Details below.

## Fix first

| Measure | Problem | What goes wrong for the user |
|---|---|---|
| Sales YTD | `TOTALYTD` is pointed at `Sales[OrderDate]`, a column on the fact table, and Calendar is not marked as the model's date table. | YTD is built from only the dates that have sales rows. Days with no orders are missing, so YTD figures can be wrong or skip periods without raising an error. |
| Margin % | Plain `/` with no `DIVIDE`. | Where sales are zero or blank (a new store, a filtered-out month) the visual shows an error, infinity or NaN rather than a clean blank. |
| Average Price | `IFERROR(... / ..., 0)` hides the divide-by-zero and returns 0, and it has no format string. | A product with no quantity shows an average price of 0, which reads as "free" rather than "no data". |
| Red Product Sales | `FILTER` over the whole Product table inside `CALCULATE`. | Works, but filters on the entire expanded Product table, so it can interact with filters it shouldn't. Slower, and surprising for report authors. |
| Spend Rank (Customer column) | `FILTER` over the whole Customer table with `EARLIER`. | Correct today, but hard to read and fragile. |

### Sales YTD

Do this in two steps. First, in the model, mark `Calendar` as the date table using `Calendar[Date]` (in Power BI Desktop: Mark as date table; in TMDL: `dataCategory: Time` on the table and `isKey` on the Date column). The calendar must hold one row for every day with no gaps. The Sales to Calendar relationship on `OrderDate` already exists and is active, so nothing else needs rewiring.

Then change the measure:

Current:
```dax
TOTALYTD ( [Total Sales], Sales[OrderDate] )
```
Suggested:
```dax
TOTALYTD ( [Total Sales], 'Calendar'[Date] )
```
YTD is now built from a complete calendar instead of whichever order dates happen to exist. If Bramble's financial year doesn't end on 31 December, add the year-end date as a third argument, for example `"30/06"`. I can't tell which you use from the model, so please check with finance; a calendar year versus a financial year is a common reason YTD "looks off".

### Margin %

Current:
```dax
( SUM ( Sales[SalesAmount] ) - SUM ( Sales[TotalCost] ) ) / SUM ( Sales[SalesAmount] )
```
Suggested:
```dax
VAR SalesAmount = SUM ( Sales[SalesAmount] )
VAR Cost = SUM ( Sales[TotalCost] )
RETURN
    DIVIDE ( SalesAmount - Cost, SalesAmount )
```
This returns blank instead of an error when there are no sales, and names the pieces once. The ratio is already calculated correctly at total level (sum divided by sum, not an average of row percentages), so totals will not change.

If finance says the percentage itself is wrong, not just blank or erroring, the cause is not in this DAX. Ask what they are comparing it to. Likely suspects: `TotalCost` in the source may not include everything finance counts as cost (freight, discounts, returns), or their margin may be on a different base. Also compare dates like for like: if their report slices by ship date and this model uses order date (the active relationship), the same selection gives different numbers. That is a data and definition question I can't settle from the model alone.

### Average Price

Current:
```dax
IFERROR ( SUM ( Sales[SalesAmount] ) / SUM ( Sales[Quantity] ), 0 )
```
Suggested:
```dax
DIVIDE ( SUM ( Sales[SalesAmount] ), SUM ( Sales[Quantity] ) )
```
Also set a format string, for example `#,0.00`; it has none now. A product that sold nothing then shows an empty cell instead of a price of 0.

### Red Product Sales

Current:
```dax
CALCULATE ( [Total Sales], FILTER ( Product, Product[Colour] = "Red" ) )
```
Suggested:
```dax
CALCULATE ( [Total Sales], KEEPFILTERS ( Product[Colour] = "Red" ) )
```
This filters only the Colour column. `KEEPFILTERS` respects a Colour slicer, so picking "Blue" gives blank rather than red sales. If you want it to always show red whatever the slicer says, drop `KEEPFILTERS`.

### Spend Rank (calculated column on Customer)

Current:
```dax
COUNTROWS ( FILTER ( Customer, Customer[TotalSpend] > EARLIER ( Customer[TotalSpend] ) ) ) + 1
```
Suggested:
```dax
RANKX ( ALL ( Customer ), Customer[TotalSpend], , DESC, Skip )
```
Same ranking as today (ties share a rank and the next rank is skipped), with no `EARLIER`.

## Worth tidying

- **Total Quantity** is written `SUM ( [Quantity] )`. It works, but write `SUM ( Sales[Quantity] )` so a reader can tell it is a column. No description.
- **Product Share** calls `Sales[Total Sales]`; write `[Total Sales]`, since it is a measure. Also check the denominator: `ALL ( Product )` clears filters on the Product table only, so a Category or Subcategory slicer still applies and the share is "of the selected category", not "of all sales". If finance wants share of everything, use `REMOVEFILTERS ( Product, Subcategory, Category )`.
- **Sales All Stores**: swap `ALL ( Store )` for `REMOVEFILTERS ( Store )`. Same result, clearer intent.
- **Order Size Band** has three nested IFs; `SWITCH ( TRUE (), [Total Sales] > 100000, "Large", [Total Sales] > 50000, "Medium", [Total Sales] > 10000, "Small", "Tiny" )` reads top to bottom. Confirm the thresholds are the business's bands.
- **Late Shipments**: the description says "Quantity shipped late", but the measure counts order lines, not units. Reword it or change the measure.
- **Descriptions** are missing on Total Sales, Average Price and Total Quantity.
- **Customer to Sales relationship filters both ways.** Not a DAX fault, but it can change totals and slow reports; check it is intended.
- **Targets** joins to Store by name (many-to-many) and has only a text Month, so `Sales Target` can't be compared with sales by date the way Sales YTD can.

## Flagged by the script but fine

- **Late Shipments, `FILTER ( Sales, ... )`**: the condition compares two columns on the same row (`ShipDate - OrderDate`), which is exactly when `FILTER` over the table is the right tool. Leave it, or move the flag into a column at source if Sales grows large.
- **Margin % repeated `SUM(SalesAmount)`**: handled by the variable in the corrected version above.
