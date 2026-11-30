# DAX review rules

What each rule in `dax_lint.py` looks for, why it matters, and the usual fix. To silence a rule on one measure on purpose, add the rule ID to a `BestPracticeAnalyzer_IgnoreRules` annotation on that measure, the same way Tabular Editor's Best Practice Analyzer does it.

| Rule | Severity | Looks for |
|---|---|---|
| DAX001 | warning | `/` with a denominator that isn't a number literal |
| DAX002 | warning | IFERROR or ISERROR |
| DAX003 | warning | FILTER over a whole model table |
| DAX004 | warning | a column without its table name, or a measure with one |
| DAX005 | warning | EARLIER or EARLIEST |
| DAX006 | info | the same aggregation written twice in a measure with no VAR |
| DAX007 | info | three or more nested IFs |
| DAX008 | info | a numeric measure with no format string |
| DAX009 | info | a visible measure with no description |
| DAX010 | info | ALL(table) used only to remove filters inside CALCULATE |
| DAX011 | error | time intelligence on a date column that isn't in the marked date table |

## DAX001 Division with /

`a / b` returns infinity or an error when `b` is zero, and an error turns into a broken visual. `DIVIDE(a, b)` returns blank instead, or a third argument if you give one. It is also clearer about intent.

```dax
-- before
Margin % = ( SUM ( Sales[SalesAmount] ) - SUM ( Sales[TotalCost] ) ) / SUM ( Sales[SalesAmount] )
-- after
Margin % =
VAR SalesAmount = SUM ( Sales[SalesAmount] )
VAR Cost = SUM ( Sales[TotalCost] )
RETURN DIVIDE ( SalesAmount - Cost, SalesAmount )
```

## DAX002 IFERROR and ISERROR

They catch every error, including the ones you want to hear about, and they stop the engine from working on whole columns at once. Fix the reason the error happens instead. Nine times out of ten it is a division, so DIVIDE is the fix.

## DAX003 FILTER over a whole table

`FILTER(Product, Product[Colour] = "Red")` walks every row of Product and, inside CALCULATE, filters by the whole expanded table, which can pull in filters from related tables you didn't mean to touch. Filter the column instead:

```dax
CALCULATE ( [Total Sales], Product[Colour] = "Red" )                -- replaces any filter on Colour
CALCULATE ( [Total Sales], KEEPFILTERS ( Product[Colour] = "Red" ) ) -- keeps the user's Colour filter
```

When the condition compares two columns of the same row (`Sales[ShipDate] - Sales[OrderDate] > 7`), FILTER over the table is legitimate. On a large fact table a calculated column or a source-side flag is faster.

## DAX004 Ambiguous references

Readers tell measures from columns by the table prefix: `Sales[Quantity]` is a column, `[Total Sales]` is a measure. Breaking that convention makes code harder to read and, for columns, can bind to the wrong table when names repeat.

## DAX005 EARLIER

EARLIER reaches back to an outer row context. It works, but few people can read it a month later. Put the outer value in a variable:

```dax
Spend Rank =
VAR ThisSpend = Customer[TotalSpend]
RETURN COUNTROWS ( FILTER ( ALL ( Customer[TotalSpend] ), Customer[TotalSpend] > ThisSpend ) ) + 1
```

`RANKX` is often simpler still.

## DAX006 Repeated sub-expressions

Writing `SUM(Sales[SalesAmount])` three times means three places to change and, depending on context, three evaluations. A VAR is evaluated once and names the idea.

## DAX007 Deep IF nesting

`SWITCH(TRUE(), ...)` lists the conditions top to bottom, so it's easy to read and to add a band to:

```dax
SWITCH (
    TRUE (),
    [Total Sales] > 100000, "Large",
    [Total Sales] > 50000, "Medium",
    [Total Sales] > 10000, "Small",
    "Tiny"
)
```

## DAX008 Missing format string

Without one, every visual shows the raw number (often with too many decimals) and each report author formats it differently. Text and colour measures are skipped.

## DAX009 Missing description

The description is what people see when they hover a field in the Data pane. One sentence on what the measure counts, and anything surprising about it, saves a lot of messages.

## DAX010 ALL as a filter remover

Inside CALCULATE, `ALL(Store)` and `REMOVEFILTERS(Store)` do the same thing. REMOVEFILTERS says what you mean. Keep ALL where you need the table it returns, for example as the first argument of FILTER.

## DAX011 Time intelligence without a marked date table

Time intelligence functions assume a calendar with one row per day and no gaps. A date column on a fact table has gaps wherever nothing happened, so year-to-date and prior-year results come out wrong without any error. Point the function at the marked date table: `TOTALYTD([Total Sales], 'Date'[Date])`.
