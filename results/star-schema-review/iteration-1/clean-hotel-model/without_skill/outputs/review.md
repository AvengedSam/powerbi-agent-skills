# Design review: Hotel Bookings semantic model

**Verdict: the design is sound and ready to hand over.** I found no structural problems. A few small points are worth knowing or tidying before you go.

## What I checked

I read every TMDL file: the model, the relationships, the 12 tables, the shared expressions and the measures.

## Structure

- **Clean star schema.** There is one fact table, `Bookings`, at one row per booking (119,208 rows). It has 11 dimensions around it: Date, Hotel, Country, Market Segment, Distribution Channel, Deposit Type, Customer Type, Guest Type, Lead Time Band, Special Requests and Booking Status.
- **Relationships.** There are 11 relationships, all many-to-one from the fact to a dimension and all single-direction. None are bidirectional, inactive or many-to-many. There are no snowflaked dimensions and no dimension-to-dimension links.
- **Keys.** Every dimension has a hidden integer surrogate key flagged `isKey`, and the fact holds the matching hidden foreign key.
- **Fact table.** It carries only keys, the numeric columns the measures use, and the `is_canceled` flag. Everything is hidden, `summarizeBy: none`, and the model sets `discourageImplicitMeasures`, so users can only report through measures.
- **Date table.** It has a continuous calendar (July 2015 to August 2017) and a proper date key column. Text columns sort by hidden numeric columns (Month, Quarter, Year Month, Day Name). It joins on arrival date only.
- **Other dimension sorting.** Lead Time Band, Special Requests and Booking Status sort by their key, so the order is logical rather than alphabetical.
- **Descriptions and folders.** Tables, columns and measures have plain-language descriptions. Measures are grouped in display folders (Volume, Price, Guests, Comparison, KPI Change).
- **Measures.**
  - They are readable and reuse each other, for example Kept Bookings = Bookings minus Cancelled Bookings.
  - Ratios use `DIVIDE`.
  - Variables are named descriptively.
  - Filters on dimension columns use `KEEPFILTERS`, which is the correct pattern.
  - Formats are consistent: percentages to 1 decimal, euros with a symbol, counts with thousands separators.
- **Data loading.** All tables load through one `ReadCsv` function and one `DataRoot` parameter. Columns are selected and typed explicitly, and the query groups are tidy.

## Things to tell your successor

These are not defects. They are the things most likely to cause surprise after handover.

1. **The source is a public GitHub URL, not a database.** `DataRoot` points at raw files in a GitHub repo, so refresh depends on that repo staying available and unchanged. Anyone taking the model over needs to know this. If the source ever moves, only the `DataRoot` parameter needs to change.
2. **The "change" measures are fixed to January to August, 2017 against 2016.** The KPI Change group (Bookings Change, Cancellation Rate Change and so on) hardcodes `Year = 2017`, `Month Number <= 8` and the "vs 2016" label text. The descriptions say this is deliberate, because it is the only like-for-like window in the data. If new data arrives, these measures will not move on their own.
3. **Average Daily Rate is a simple average of each booking's rate.** It is not revenue divided by nights. A 1-night and a 14-night booking weigh the same. This is documented as "across all bookings", and Kept Stay Value and Kept Room Nights are there if a night-weighted rate is wanted. The new owner should know which one the report quotes.
4. **Cancelled means cancelled or no-show.** `is_canceled` includes no-shows, and the table description says so. The base column is not simply the source's cancelled flag.
5. **Colour measures hold hex codes.** The chip colour measures (`... Colour`) hard-code the colours. A palette change means editing several measures.
6. **Only arrival date is modelled.** There is no booking-date relationship, so there are no "bookings made in month X" views. This looks intentional, but it is a limit.

## Optional tidy-ups

- `Lead Time Band` and `Special Requests` keys do not have `isAvailableInMdx: false` like the other keys. Harmless, but inconsistent.
- The `INTEGER_FORMATTING` and `PROVIDE_FORMAT_STRING_FOR_MEASURES` rule suppressions on the label and colour measures are reasonable, because those measures return text. The new owner will see them in the Best Practice Analyzer, so a one-line comment explaining them would help.
- `Countries` counts distinct country keys in the fact table, so it counts only countries that have bookings. That is probably what you want, but it is worth being aware of.
- There are no security roles. If the model will be shared more widely, confirm that is intended.

## Bottom line

No design changes are needed. A short handover note covering the data source, the fixed January to August comparison window, and the Average Daily Rate and cancellation definitions would cover the points a new owner is most likely to trip over.
