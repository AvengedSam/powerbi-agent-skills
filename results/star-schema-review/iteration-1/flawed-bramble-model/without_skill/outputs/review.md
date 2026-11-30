# Bramble Sales: star schema review

**Short answer: mostly, but not properly.** The core is a star (Sales fact, with Product, Customer, Store and Calendar around it), and Product is snowflaked through Subcategory and Category. Your two symptoms come from two specific problems: the Targets table and the Customer relationship.

## Why totals by store go wrong when you add targets

Targets is related to Store on a **text name**, `Targets.StoreName -> Store.StoreName`, and the relationship is set to **many-to-many** (`toCardinality: many`).

- `Store.StoreName` is not a key. Two stores with the same name (or trailing spaces or case differences) will match each other and duplicate or mis-assign targets.
- Many-to-many has no unique side, so the join is ambiguous. Targets also has no relationship to Calendar, so the `Month` column (a text field on Targets) cannot be sliced by the real date table.
- Targets is at store and month grain, while Sales is at order-line grain. When you put Store (or Region) with both Total Sales and Sales Target in a visual, the two measures are filtered by different paths and the totals and subtotals stop agreeing. Any visual using the Calendar or Region filters Sales but not Targets (or filters Targets differently), so the target is repeated or unfiltered.

**Fix:**
1. Add `StoreKey` to FactTargets (resolve it in the source or Power Query by joining to DimStore), and relate `Targets.StoreKey -> Store.StoreKey` as a normal one-to-many, single direction.
2. Add a real date key to Targets (first day of the month) and relate it to `Calendar.Date`, or add a month-level key to Calendar. Drop the text `Month` and `StoreName` columns from Targets once the keys exist.
3. Keep Targets as its own fact table. Do not try to merge it into Sales.
4. Make 'Sales Target' safe at other grains, for example with a check using ISFILTERED on any dimension Targets cannot be filtered by, returning BLANK instead of a misleading number.

## Why the customer slicer does weird things

`Sales.CustomerKey -> Customer.CustomerKey` is set to **bidirectional** cross-filtering. A Customer slicer then filters Sales, and Sales in turn filters Store, Product, Calendar and anything else related to Sales. Slicer items shrink or vanish depending on other selections, and the filter can ripple through the whole model, which also makes the model ambiguous and slower.

**Fix:** set the relationship to single direction (Customer filters Sales). If you need "only customers with sales", use a measure on the slicer visual instead.

Also: `Customer[Spend Rank]` is a calculated column using `EARLIER` with a `FILTER` over the whole Customer table, and `TotalSpend` is a stored number on the dimension. Both are static snapshots of spend and do not respond to slicers (and the rank is quadratic in customer count). Turn them into measures, or remove them, and keep the dimension descriptive.

## Other star schema issues

- **Snowflaked product dimension**: Product -> Subcategory -> Category is a three-table chain. Flatten into one Product dimension (Product, Subcategory, Category columns), which removes two tables and two relationships.
- **Fact table key columns summarise by Sum**: `CustomerKey` and `StoreKey` in Sales have `summarizeBy: sum`. Set to none and hide them (hide all keys and foreign keys from the field list).
- **Calendar is thin and not marked as a date table**: only Date, Year and Month (Month is text with no sort column). Add a Month number sort column and mark it as the date table. It must be a continuous range covering all dates.
- **Inactive ShipDate relationship**: fine as a role-playing date, but no measure uses `USERELATIONSHIP`, so it is unused. Either add a ship-date measure or drop it. The `Late Shipments` measure does not need it.
- **`Sales[Margin]` calculated column** duplicates what a measure does. It should be a measure (`SUMX` or `[Total Sales] - [Total Cost]`) so it costs no storage.

## DAX issues worth fixing

- `Margin %`: division by `SUM` with the `/` operator can raise a divide-by-zero error. Use `DIVIDE` and reuse base measures.
- `Average Price`: `IFERROR(..., 0)` hides errors and shows 0 where it should show blank. Use `DIVIDE`.
- `Total Quantity = SUM ( [Quantity] )`: sums a measure-style reference to the column. It should be `SUM ( Sales[Quantity] )`.
- `Red Product Sales`: `FILTER ( Product, ... )` over the whole table; use `KEEPFILTERS ( Product[Colour] = "Red" )` as a simple column predicate.
- `Sales YTD`: `TOTALYTD` is applied to `Sales[OrderDate]`. Use the `Calendar[Date]` column so it works against the date table (and it needs the date table marked).
- `Late Shipments`: `FILTER ( Sales, ... )` row by row; the label says "Quantity" but it counts rows. Fix the description or the measure.
- `Order Size Band`: a measure returning text cannot be used as a slicer or axis, and the hardcoded thresholds belong in a parameter table or banding table.
- `Product Share` and `Sales All Stores`: `ALL ( Product )` / `ALL ( Store )` are fine as intent, but note `Product Share` removes filters from the product dimension only; the subcategory and category tables are separate, so a Category slicer will not be cleared. Flattening the dimension resolves that.
- Measures that format numbers inconsistently: `Average Price` and `Order Size Band` have no format string, and `Margin %` and others do.

## Suggested order of work

1. Fix the Customer relationship to single direction (quick, likely fixes the slicer).
2. Rebuild the Targets relationship on `StoreKey` plus a date key (fixes the store totals).
3. Flatten Product, Subcategory and Category.
4. Mark the Calendar as a date table, add sort columns, and hide keys.
5. Clean up the measures above.

I reviewed the model definition files only; I did not have the source data, so I could not check for duplicate store names, but that is the first thing to check in `DimStore` and `FactTargets`.
