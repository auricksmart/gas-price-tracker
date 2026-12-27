# Interview notes

## 1. Fetch and store

`settings.py` reads the project’s .env so the working directory can change. `eia_client.py` requests the regular gasoline series together and converts each usable response row into an area, week and price. `database.py` uses area plus week as a primary key. Re-importing a week updates its price in place.

`prices.py` checks the saved refresh time before going online. On failure the app can show the previous rows with a warning. Without a key it reads a separate fictional CSV made by `tools/make_sample.py`. The tests fake HTTP responses and use temporary databases. `tools/verify.py` runs those tests and checks a short-lived local server.

## 2. Dashboard

`app.py` sets the theme and navigation. `ui.py` holds the reusable Streamlit controls and caches the public sample. `analysis.py` turns the selected area's reports into a weekly series. A missed report leaves a gap. Average and change calculations require a complete window.

`pages/dashboard.py` computes the headline numbers before narrowing the dates for the plot and table. `charts.py` uses Altair so each point has a date and a price on hover. Changing the chart window leaves the latest reading alone.

## 3. Comparing areas

`pages/compare.py` lines up series by survey date. Each column holds one area. The chart keeps the available dates, but the cost table uses the most recent row with a value in every selected column. Subtracting that row's minimum gives the per-gallon gap.

## 4. Fill-up signal

`fill_signal` compares the latest price with its four-week average, then looks at the two-week change. It returns plain advice and the two differences in cents. `outlook.py` puts the numbers and rule next to the advice so someone can check the reasoning.

## 5. Price estimate

`forecast.py` uses Python's built-in linear regression to measure the slope across eight weeks. It adds that weekly slope to the latest price once for each week ahead. To check the method, the code hides newer prices, predicts a past week and compares the result with the actual report.
