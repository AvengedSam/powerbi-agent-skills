# Model review: Bramble Sales

Not quite. Bramble Sales has the right bones: one sales fact (`Sales`, one row per order line) with Store, Customer, Product and Calendar around it. Two things break it. Targets is joined to Store by store name with a many-to-many relationship, and the Customer relationship filters both ways. Those explain your two symptoms. There is also no marked date table, and Product, Subcategory and Category are snowflaked.

## Model shape

```mermaid
erDiagram
    Calendar ||--o{ Sales : "OrderDate (active)"
    Calendar ||--o{ Sales : "ShipDate (inactive)"
    Store ||--o{ Sales : "StoreKey"
    Customer ||--o{ Sales : "CustomerKey (BOTH directions)"
    Product ||--o{ Sales : "ProductCode (text)"
    Subcategory ||--o{ Product : "SubcategoryKey"
    Category ||--o{ Subcategory : "CategoryKey"
    Store }o--o{ Targets : "StoreName (many-to-many, text)"
```

Targets has no link to Calendar at all.

## Fix first

| Change | Why | Effort |
|---|---|---|
| Replace the Targets-to-Store many-to-many with a proper one-to-many on `StoreKey`. Add `StoreKey` to Targets in the source query or Power Query, then drop the `StoreName` join. | This is your "totals by store go wrong when I add targets" problem. Store names are not guaranteed unique, so a store name that appears twice in `Store` repeats its targets and inflates the total. A name that doesn't match exactly (spelling, trailing space) gives blank targets. Joining on the key makes both facts filter by the same store. | Medium: a source or Power Query change, so it needs a refresh to test |
| Give Targets a date link. Turn `Month` (text) into a real date (first of month), then join it to `Calendar[Date]`, or to a month-level column on the calendar. | Targets are monthly and sales are daily. Today the Calendar filters Sales but not Targets, so a year or month slicer leaves the target at its all-time total next to filtered sales. Join at month level and compare at that level, not by pushing a monthly target onto each day. | Medium |
| Set the Customer relationship to single direction (dimension filters fact). Remove `crossFilteringBehavior: bothDirections`. | This is your "customer slicer does weird things" problem. With both-direction filtering, whatever else is on the page (store, product, date) filters the list of customers shown in the slicer, and the options change as you click. It also creates ambiguous paths and slows queries. If one measure needs the reverse direction, use `CROSSFILTER` inside that measure. | Low: one setting, and it is safe to script |
| Mark `Calendar` as the date table, and make it a proper continuous calendar: add a month number to sort `Month` (and a month name column that sorts), and check the dates run without gaps. | Time intelligence needs a marked date table. `Sales YTD` currently uses `Sales[OrderDate]`, which is on the fact. It should use `Calendar[Date]`. As written it is not a reliable year-to-date. | Low to medium |

Marking the date table and fixing `Sales YTD` should be tested together, because the measure changes meaning.

## Worth doing

- **Hide the foreign keys and facts users shouldn't use**: `Sales[CustomerKey]`, `StoreKey`, `ProductCode`, `OrderDate`, `ShipDate`, `Product[SubcategoryKey]` and `Subcategory[CategoryKey]`. Switch on "discourage implicit measures" and hide the summable columns (`Sales[SalesAmount]`, `Quantity`, `TotalCost`, `Margin`, `Customer[TotalSpend]`, `Calendar[Year]`). Note `Sales[CustomerKey]` and `StoreKey` are set to summarise by sum, which is meaningless for keys.
- **Flatten Product, Subcategory and Category into one Product dimension** in Power Query or the source view, with a Category > Subcategory > Product hierarchy. Users then look in one table. Doing this also lets you remove the text join below.
- **Use a whole-number product key.** `Sales[ProductCode]` to `Product[ProductCode]` joins on text. Add an integer surrogate key to both sides.
- **Handle the inactive `ShipDate` relationship.** No measure uses it. The only ship-date measure, `Late Shipments`, subtracts the two dates on the fact row and never uses the relationship. Either add something like `Sales by Ship Date` with `USERELATIONSHIP(Sales[ShipDate], Calendar[Date])`, or remove the relationship.
- **Fix measure problems:**
  - `Total Quantity = SUM ( [Quantity] )` should be `SUM ( Sales[Quantity] )`. Check it evaluates at all.
  - `Average Price` wraps the division in `IFERROR(..., 0)`. Use `DIVIDE`, which handles zero for you. A zero price hides missing data. It also has no format string.
  - `Margin %` uses `/`, so it errors on zero sales. Use `DIVIDE`.
  - `Order Size Band` has no format string or sensible total. A text measure that depends on the filter context will show odd results at the total row.
  - `Product Share` sits in the Product dimension. Move it to `Sales` or a measures table.
- **Remove the calculated column `Sales[Margin]`.** It is stored for every row. Compute it in the source query or use a measure, as `Margin %` already does.
- **Review the `Customer` columns.** `TotalSpend` is a stored snapshot attribute that won't respond to date or store slicers, and `Spend Rank` (a calculated column using `EARLIER`) is computed against the whole customer table, so it won't change with a filter either. If people expect "rank in the selected period", that needs a measure.
- **Turn off auto date/time** (File > Options > Current file > Data load). It builds a hidden date table per date column.
- Add descriptions to the measures that lack them (`Total Sales`, `Average Price`, `Total Quantity`, `Order Size Band`).

## Flagged by the script but fine

- **"Product filters one table and is filtered by another" (snowflake):** this is a real pattern here and appears under Worth doing, not a bug on its own. Totals are correct as it stands. It makes the model harder to use, not wrong.
- **`Sales[Margin]` calculated column:** low impact on a model this size. Worth tidying, not urgent.
