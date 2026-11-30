# Model review: Hotel Bookings

The design is in good shape and I found nothing that needs fixing before you hand it over. It is a clean star schema: one fact table (`Bookings`, one row per booking) with 11 dimensions around it. The checker (`model_check.py`) returned no findings, and reading the TMDL by hand turned up nothing it missed.

## Model shape

```mermaid
erDiagram
    Date ||--o{ Bookings : arrival_date_key
    Hotel ||--o{ Bookings : hotel_id
    Country ||--o{ Bookings : country_id
    "Market Segment" ||--o{ Bookings : market_segment_id
    "Distribution Channel" ||--o{ Bookings : distribution_channel_id
    "Deposit Type" ||--o{ Bookings : deposit_type_id
    "Customer Type" ||--o{ Bookings : customer_type_id
    "Guest Type" ||--o{ Bookings : guest_type_id
    "Lead Time Band" ||--o{ Bookings : lead_band_id
    "Special Requests" ||--o{ Bookings : requests_band_id
    "Booking Status" ||--o{ Bookings : status_id
```

I agree with the script's reading: `Bookings` is the only fact and the other 11 tables are dimensions. None are snowflaked.

## What I checked and found right

- **Relationships:** all 11 are one-to-many, single direction, dimension to fact, on whole-number keys. There are no many-to-many, both-direction or inactive relationships.
- **Date table:** `Date` is marked as the date table and covers 1 Jul 2015 to 31 Aug 2017, matching the data. Month, quarter, year-month and day name all have hidden sort-order columns.
- **Hidden columns:** every key and every numeric fact column is hidden, and `discourageImplicitMeasures` is on, so people can only build reports from dimension attributes and your measures.
- **Measures:** all live on `Bookings`, grouped into display folders (Volume, Price, Guests, Comparison, KPI Change). Every one has a description, and the numeric ones have format strings. The text measures (chip labels and colours) have no format string, and they are explicitly set to ignore that rule.
- **Calculated columns:** there are none. Everything is computed in the source files.
- **Documentation:** the tables and columns carry descriptions, including how "cancelled" is defined (cancelled or no-show).

## Worth doing before the handover

These are not design problems. They are things the next owner will ask about.

- **The KPI change measures are fixed to one window.** `Bookings Change`, `Cancellation Rate Change` and the other `... Change` measures compare Jan to Aug 2017 with Jan to Aug 2016. This is documented in each description and is right for this data, which ends in August 2017. Say so in the handover note, because new data won't move the window.
- **Hotel names are written into two measures.** `City Hotel Cancellation Rate` and `Resort Hotel Cancellation Rate` use the literal names from the Hotel table. That is fine for two hotels, but a third hotel would need its own measure.
- **The data comes from files, not a database.** The sources are `ReadCsv(...)` calls (`fact_booking.csv.gz`, `dim_*.csv`). Tell the new owner where those files live and how they are produced, since refresh depends on it.
- **Only arrival date is modelled.** `Bookings` has no booking date or departure date. If someone later needs bookings by when they were made, that means a second date key on `Bookings`, an inactive relationship to `Date` and a `USERELATIONSHIP` measure. Nothing is missing today.

## Flagged by the script but fine

Nothing was flagged.
