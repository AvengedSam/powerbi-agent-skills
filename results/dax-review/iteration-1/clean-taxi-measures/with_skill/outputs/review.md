# DAX review: NYC Taxi Trips

I checked all 17 measures, and there is nothing you need to change before publishing. The checker found no issues, and I read each measure in full as well.

What I looked at, and why it holds up:

- **Ratios** (`Average Fare`, `Card Tip %`, `Average Speed mph`, the airport shares) all use `DIVIDE`. Speed is total miles over total time, so it stays correct at any total.
- **Share of Trips / Share of Revenue** use `REMOVEFILTERS ( Location )` on purpose. Slicers still apply, and only the location filter is dropped. The descriptions say so.
- **Airport Trips / Airport Revenue** filter on the two location key columns with `KEEPFILTERS`, not on a whole table. They combine with other filters instead of replacing them.
- **Drop-off Trips** uses `USERELATIONSHIP` on the inactive drop-off relationship, which exists in the model.
- **Weekday / Weekend Trips per Day** filter the `Is Weekend` column and use `KEEPFILTERS`.
- All measures have a format string, a display folder and a description.
