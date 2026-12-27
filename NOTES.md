# Interview notes

## 1. Fetch and store

`settings.py` reads the project’s .env so the working directory can change. `eia_client.py` requests the regular gasoline series together and converts each usable response row into an area, week and price. `database.py` uses area plus week as a primary key. Re-importing a week updates its price in place.

`prices.py` checks the saved refresh time before going online. On failure the app can show the previous rows with a warning. Without a key it reads a separate fictional CSV made by `tools/make_sample.py`. The tests fake HTTP responses and use temporary databases. `tools/verify.py` runs those tests and checks a short-lived local server.
