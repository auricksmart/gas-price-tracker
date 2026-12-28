# How the tracker works

A useful way to read the code is to follow a single price from the API to the dashboard, then follow a receipt into a trip estimate.

## From a survey to a chart

1. [The EIA client](eia_client.py) requests regular gasoline prices for 29 areas in one call. It checks the series code, units, date and value before returning each price. Withheld values leave holes in the history.
2. [The database](database.py) uses the area code and survey week as a composite primary key. If EIA corrects a report, importing it again updates the original row.
3. [The cache](prices.py) keeps older reports available during outages. [The shared controls](ui.py) label the actual source on screen and pass it to [the CSV exporter](exports.py). Fictional prices stay out of the live table.
4. [The dashboard](pages/dashboard.py) calculates the latest price and rolling averages before applying the chart’s date filter. That keeps the headline figures consistent while you explore older dates.

On [Compare](pages/compare.py), each column represents an area. The chart shows the available reports. The comparison table uses the latest week they all have in common. Otherwise, a late report could make two different Mondays look like a price gap between regions.

## What the forecast measures

[The estimate](forecast.py) takes the slope of a line fitted to eight weekly prices. It starts at the latest observed price and adds that slope once per week ahead. An incomplete window produces no estimate.

To test a four-week forecast for a past Monday, I hide everything after the Monday four weeks earlier. I compare the prediction with the actual price, then repeat the calculation using the last known price as the prediction. Both methods are scored on the same dates. [The tests](tests/test_forecast.py) check the forecast and its errors.

## Why the middle receipt matters

The public demo has a **Try example receipts** button on the [fill-up log](pages/fillups.py). Here is the entire example.

| Stop | Odometer | Gallons added | Cost | What counts toward MPG |
| --- | ---: | ---: | ---: | --- |
| Full tank | 42,000 | 10 | $32.00 | Establishes the starting level |
| Partial fill | 42,120 | 4 | $13.20 | Counts at the next full tank |
| Full tank | 42,300 | 6 | $19.80 | Closes the interval |

The driver spent `$65` overall. Only `$33` covers the 300 miles between full tanks. Counting all 10 gallons added after the first stop gives **30 MPG** and **11¢ per mile**. Ignoring the partial stop would give 50 MPG.

[The log](fuel_log.py) stores the original receipts. Editing an older receipt recalculates the intervals that depend on it. [Trip cost](pages/trip.py) can reuse total eligible miles divided by total eligible gallons, so longer intervals get their proper weight.

## What can send an email

[The alert checker](check_alerts.py) runs separately from Streamlit. It fetches a fresh report, skips missing areas and checks each saved target. After a successful send it records the survey week. A second run for the same report skips those targets. A failed login rolls the transaction back. [The SMTP tests](tests/test_alerts.py) use a fake mail server.

[The public demo](streamlit_app.py) forces sample prices and temporary per-session storage. It never runs the email checker. [The navigation test](tests/test_navigation.py) creates two visitors and verifies that the second sees neither the first visitor’s receipts nor their targets.

[Back to the project](README.md) · [Tradeoffs and sources](DECISIONS.md)
