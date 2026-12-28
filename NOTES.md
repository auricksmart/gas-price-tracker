# Interview notes

## 1. Fetch and store

`settings.py` reads the project’s .env so the working directory can change. `eia_client.py` requests the regular gasoline series together and converts each usable response row into an area, week and price. `database.py` uses area plus week as a primary key. Re-importing a week updates its price in place.

With a key, the first price page and **Refresh data** request EIA prices immediately. On ordinary reruns `prices.py` checks the saved refresh time. Failed requests show a warning and keep saved EIA prices when available. Missing keys and failures without saved prices use the separate fictional CSV made by `tools/make_sample.py`. Labels and exports follow the actual source. The tests use simulated responses and temporary databases. `tools/verify.py` runs the tests and checks a short-lived local server.

## 2. Dashboard

`app.py` sets the theme and navigation. `ui.py` holds the reusable Streamlit controls and caches the public sample. `analysis.py` turns the selected area's reports into a weekly series. A missed report leaves a gap. Average and change calculations require a complete window.

`pages/dashboard.py` computes the headline numbers before narrowing the dates for the plot and table. `charts.py` uses Altair so each point has a date and a price on hover. Changing the chart window leaves the latest reading alone.

## 3. Comparing areas

`pages/compare.py` lines up series by survey date. Each column holds one area. The chart keeps the available dates, but the cost table uses the most recent row with a value in every selected column. Subtracting that row's minimum gives the per-gallon gap.

## 4. Fill-up signal

`fill_signal` compares the latest price with its four-week average, then looks at the two-week change. It returns plain advice and the two differences in cents. `outlook.py` puts the numbers and rule next to the advice so someone can check the reasoning.

## 5. Price estimate

`forecast.py` uses Python's built-in linear regression to measure the slope across eight weeks. It adds that weekly slope to the latest price once for each week ahead. To check the method, the code hides newer prices, predicts a past week and compares the result with the actual report.

## 6. Fill-up log

`fuel_log.py` checks receipt dates and odometers, then saves the raw entries. Each time the log opens it recalculates totals in odometer order. The first full tank is the starting point. At the next full tank, miles divided by all gallons added gives MPG. Fuel spending over those same miles gives cost per mile.

`pages/fillups.py` has the forms, receipt table and trends. `personal.py` gives each public demo session its own temporary database. Local use keeps receipts in the same SQLite file as the prices.

## 7. Trip cost

`pages/trip.py` chooses an area average or a pump price. It can reuse the log's weighted MPG. Divide total miles by MPG to get gallons, then multiply by the price per gallon. A switch doubles one-way miles for a return trip.

## 8. Price alerts

`pages/targets.py` saves a threshold for each area. `check_alerts.py` fetches a new report each time and skips areas absent from the newest week. `alerts.py` keeps the matching rule, message text and SMTP call separate. The test suite replaces SMTP with a fake. A dry run only previews matches.

The checker records the survey week after a successful send. A second run for that week does not resend the same alert. If the mail server rejects the login, the database transaction rolls back.

## 9. CSV downloads

`exports.py` reshapes selected areas to one row per reported week and area. Rows carry an area code, name, unit price and source. The receipt export keeps amounts and calculated mileage but drops internal SQLite IDs. The buttons download directly in the browser.

## 10. Station map

`stations.py` gets the ZIP center offline. A small Overpass query looks for OpenStreetMap fuel nodes, ways and relations. Ways and relations use the center supplied by Overpass. Sorting by straight-line distance puts nearby entries first. `pages/map.py` plots labeled PyDeck markers through Streamlit and links each table row to the source map.

## Testing and sharing

The navigation tests cover all six pages with four different price sources or conditions. They check sample data, a successful simulated API reply, a first visit without internet and a failed refresh with saved prices. A fake mail server verifies delivery behavior without sending messages.

The ZIP comes from a committed Git snapshot. It includes the program, tests, sample history, setup guide and screenshots. The recipient creates a new virtual environment. Local databases and credentials stay on the original computer.
