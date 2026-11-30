# Star schema rules

What each rule in `model_check.py` looks for, why it matters and the usual fix.

| Rule | Severity | Looks for |
|---|---|---|
| MOD001 | warning | a relationship that filters both ways |
| MOD002 | warning | a many-to-many relationship |
| MOD003 | info | a table that is filtered by one table and filters another (snowflake) |
| MOD004 | warning | a relationship key that isn't a whole number or a date |
| MOD005 | warning | a visible foreign key |
| MOD006 | error | date columns in the model but no table marked as the date table |
| MOD007 | info | measures stored in a dimension table |
| MOD008 | warning | an inactive relationship that no measure turns on |
| MOD009 | warning | auto date/time switched on |
| MOD010 | info | a table with no relationships |
| MOD011 | info | a calculated column on a fact table |
| MOD012 | info | visible numeric columns that can be summed implicitly |

## MOD001 Both-direction filtering

A both-direction relationship lets a fact filter a dimension, which then filters every other fact joined to it. Results start depending on what else is on the page, ambiguous paths appear, and queries slow down. Keep relationships single direction. If one measure needs the reverse direction, turn it on just there: `CALCULATE([Customers], CROSSFILTER(Sales[CustomerKey], Customer[CustomerKey], BOTH))`.

## MOD002 Many-to-many

Many-to-many usually means two tables were joined on a column that isn't unique on either side, often because a dimension is missing. Targets set per store per month and sales per store per day both belong on a Store dimension with a unique key (and a calendar at the right grain), not joined to each other on a store name.

## MOD003 Snowflaked dimensions

Product -> Subcategory -> Category works, but report users see three tables for one idea and every filter takes an extra hop. Merge the levels into one Product dimension in Power Query (or the source view) and add a Category > Subcategory > Product hierarchy.

## MOD004 Text keys

Text keys take more memory and join more slowly than integers. Add a whole-number surrogate key in the source or in Power Query and join on that. Dates as keys to a date table are fine.

## MOD005 Visible foreign keys

`Sales[CustomerKey]` next to `Customer[CustomerName]` invites people to slice by the key on the fact. That works until someone filters a measure from another fact. Hide every key; people pick attributes from the dimension.

## MOD006 No marked date table

Time intelligence needs one continuous calendar marked as the date table. Build it in Power Query or with CALENDAR, give it the columns people slice by (year, month name with a sort order, week), mark it, and join every fact date to it.

## MOD007 Measures in a dimension

Measures work wherever they live, but people look for them on the fact or in a dedicated measures table. Moving a measure doesn't break reports that use it.

## MOD008 Unused inactive relationship

An inactive relationship does nothing until a measure calls USERELATIONSHIP. If there is no such measure, either the relationship is dead weight or a measure is missing (for example "Sales by ship date").

## MOD009 Auto date/time

With auto date/time on, Power BI adds a hidden date table for every date column in the model. That costs memory, and those hidden tables compete with the real calendar in the field list. Turn it off under File > Options > Current file > Data load.

## MOD010 Disconnected tables

A table with no relationships can't filter anything and nothing filters it. That's right for a measures table or a what-if parameter. Anything else probably needs a relationship.

## MOD011 Calculated columns on a fact

They are evaluated for every row at refresh and stored uncompressed compared with source columns. Most can be computed in the source query (`SalesAmount - TotalCost` belongs in SQL or Power Query) or replaced by a measure.

## MOD012 Implicit measures

When numeric columns are visible and set to summarise, anyone can drag `Sales[SalesAmount]` into a visual and get a sum that bypasses your measure logic. Write explicit measures, hide the columns, and switch on "discourage implicit measures" in the model properties.
