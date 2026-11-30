# Bramble Sales: DAX review, what to fix first

I read every table, measure and relationship in the model. I could not run queries against data, so the findings come from the code. Where I'm inferring rather than certain, I say so.

## Fix first: Sales YTD (the YTD numbers)

```dax
Sales YTD = TOTALYTD ( [Total Sales], Sales[OrderDate] )
```

Two problems:

1. **It uses the fact table's date column, not the Calendar.** Time intelligence should run over a proper date table. When a visual slices by Calendar Year or Calendar Month, those Calendar filters are not removed by the YTD calculation. They keep applying through the Orders relationship, so the "YTD" gets cut back to the selected month and looks like a month-to-date or just a monthly figure. That matches "YTD looks off".
2. **Calendar is not marked as a date table.** `Calendar[Date]` has no date table marking or key flag. The model also has auto date/time turned on (`__PBI_TimeIntelligenceEnabled = 1`), so the engine may build hidden date tables on `Sales[OrderDate]` and `Sales[ShipDate]`, and the results depend on which one gets picked up.

Fix:

- Mark `Calendar` as the date table on `Calendar[Date]`. Make sure it covers whole years with no gaps.
- Rewrite the measure:

```dax
Sales YTD = TOTALYTD ( [Total Sales], 'Calendar'[Date] )
```

- Turn off auto date/time.
- If finance's year ends in a month other than December, pass the year-end argument, for example `"31/3"` or `"30/6"`, as the third argument. Please confirm their fiscal year end.
- Related: `Calendar[Month]` is a text column with no sort-by column, so months sort alphabetically. Add a month number and sort by it.

## Fix second: Margin % (finance's margin concern)

```dax
Margin % = ( SUM ( Sales[SalesAmount] ) - SUM ( Sales[TotalCost] ) ) / SUM ( Sales[SalesAmount] )
```

The arithmetic is right as a ratio of totals. What's wrong:

- **It uses `/` instead of `DIVIDE`.** Any slice with zero sales (a store or product with no sales in the period) returns an error or infinity instead of blank. Use `DIVIDE`.
- **It repeats the same SUMs twice.** Better to build it from measures so the definition lives in one place:

```dax
Total Cost = SUM ( Sales[TotalCost] )
Gross Margin = [Total Sales] - [Total Cost]
Margin % = DIVIDE ( [Gross Margin], [Total Sales] )
```

- **Bidirectional filter on Sales to Customer.** The Customer relationship filters both ways. Any customer-based slicer changes which sales rows are included, and that can change margin and totals in ways that surprise people. Make it single direction (Customer filters Sales) unless there is a specific reason for both.
- **Question for finance:** is `TotalCost` a line total or a unit cost? If it's a unit cost, margin is overstated and the measure needs `SUMX ( Sales, Sales[Quantity] * Sales[TotalCost] )`. The name suggests a line total, but I can't confirm that from the model.
- The `Sales[Margin]` calculated column duplicates this. Averaging or summing it by mistake gives different answers from the measure. Delete it and use the measure.

Also check Margin % against the grain: sales and cost must come from the same rows, with no filter that applies to one and not the other.

## Fix third: other measures that can give wrong or misleading numbers

| Measure | Problem | Fix |
|---|---|---|
| `Total Quantity` = `SUM ( [Quantity] )` | Column is referenced without the table name. | `SUM ( Sales[Quantity] )`. |
| `Average Price` | `IFERROR (..., 0)` hides errors and shows a price of 0. It also uses sales divided by quantity, so it is an average selling price weighted by quantity. | `DIVIDE ( [Total Sales], [Total Quantity] )` (blank when no quantity). |
| `Red Product Sales` | `FILTER ( Product, ...)` over a whole table. | `CALCULATE ( [Total Sales], Product[Colour] = "Red" )`. Simpler and faster. |
| `Late Shipments` | The description says "Quantity shipped late" but it counts rows. It iterates the full fact table. | Decide whether it is orders or units. `CALCULATE ( COUNTROWS ( Sales ), FILTER ( Sales, ... ) )` is fine on rows, but use `DISTINCTCOUNT ( Sales[OrderNumber] )` if you mean orders. Rename or re-describe it. |
| `Order Size Band` | Nested IFs with hard-coded thresholds, and it returns text, so it cannot be aggregated. | Move thresholds into a small table or parameters, use `SWITCH ( TRUE (), ...)`. |
| `Sales All Stores` | `ALL ( Store )` clears Store filters but not the Targets link. Fine, but name it to say so. | Low priority. |
| `Product Share` | Written as `Sales[Total Sales]` with a table prefix on a measure. | Reference as `[Total Sales]`. |

## Model issues behind the numbers

- **Inactive ShipDate relationship** to Calendar is never used with `USERELATIONSHIP`. Nothing calculates by ship date, so any ship-date reporting will fall back to order date.
- **Targets relationship** joins `Targets.StoreName` to `Store.StoreName` as many-to-many on a text column. Duplicate store names will multiply values. Targets also carries a text `Month` column and no date, so target vs actual by month cannot use the Calendar. Join on StoreKey and a real month date.
- **Customer[Spend Rank]** uses `EARLIER` in a calculated column: slow on large customer tables and not needed. Replace it with `RANKX` in a measure.
- **Descriptions and formats:** `Margin %` and `Sales YTD` have descriptions, but `Average Price`, `Order Size Band` and `Total Quantity` lack consistent formats. Low priority.

## Suggested order

1. Mark Calendar as the date table, fix `Sales YTD` to use `Calendar[Date]`, turn off auto date/time.
2. Rebuild `Margin %` with `DIVIDE` from base measures, and confirm what `TotalCost` holds.
3. Make the Customer relationship single direction and re-check totals.
4. Clean up `Average Price`, `Total Quantity`, `Red Product Sales`, `Late Shipments`.
5. Fix the Targets relationship and month handling.

I did not change any files.
