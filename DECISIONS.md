# Design decisions and sources

## Why Lower Atlantic is the default

The [EIA table for regular gasoline](https://www.eia.gov/dnav/pet/pet_pri_gnd_a_epmr_pte_dpgal_w.htm) has no separate North Carolina series. I chose Lower Atlantic because it includes North Carolina, Florida, Georgia, South Carolina, Virginia and West Virginia. The same regional price can’t tell you which station in Raleigh is cheapest. [EIA district definitions](https://www.eia.gov/petroleum/weekly/includes/padds.php)

The [weekly survey](https://www.eia.gov/petroleum/gasdiesel/gas_proc-methods.php) measures retail prices on Monday, including taxes. I use the survey date for each point. Every comparison uses regular gasoline across all formulations.

## Why one request is enough

The [EIA v2 API](https://www.eia.gov/opendata/documentation.php) returns at most 5,000 JSON rows per request. My query filters to 29 series and a 156-week interval. Even if both endpoints fall on Mondays, that gives at most 29 × 157 = 4,553 rows. I check the reported total before saving to avoid accepting a partial response.

The first price page in a local session checks EIA whenever a key is configured. A corrected key can therefore work immediately after a restart. During that session, automatic checks are six hours apart after success and 15 minutes after failure. Manual refresh is always available with a key.

One Windows issue came from HTTPS inspection. The system trusted the certificate but the Python client’s bundled certificate list didn’t include it. The [HTTPS client](http_client.py) uses [Windows system trust](https://docs.python.org/3/library/ssl.html#ssl.SSLContext.load_default_certs) for both EIA and station lookups. Certificate and hostname verification stay enabled. Because EIA puts the key in the URL, the app uses fixed error messages instead of displaying raw request exceptions.

## Why I keep the signal and forecast separate

The fill-up suggestion is a rule of thumb. A price at least 3¢ below the four-week average gets priority. Otherwise, a two-week change of at least 2¢ in either direction drives the suggestion. I picked round thresholds to make the rule easy to check. The app hides guidance when a live report is more than ten days old.

The forecast uses a fitted slope and stops at four weeks. I anchored it at the last observed price so the line starts where the data ends. A rolling test compares mean absolute error against a flat price over up to 26 past target weeks. [Worked example](README.md#what-i-learned)

## Why the demo is separate

The personal tracker uses SQLite so it can run without a database server. One shared file would let visitors see each other’s receipts. The [public entry point](streamlit_app.py) disables local dotenv loading, forces fictional prices and enables temporary storage for each session. [The session database](personal.py) keeps receipts and alert targets separate. The demo has no need for API or email credentials.

The sample has a fixed random seed, a seasonal pattern and area-specific variation. Run `python -m tools.make_sample` to reproduce it. Its forecast errors describe the fictional data only.

## What happens if a delivery fails

[The checker](check_alerts.py) combines all eligible areas into one email. A short SQLite write transaction prevents two overlapping checks from sending the same report concurrently. A failed SMTP login leaves the targets eligible for retry. There’s still a narrow failure window if the process stops after the server accepts the message and before the database commits.

The local checker supports STARTTLS on port 587 and TLS from the start on 465. [Python SMTP documentation](https://docs.python.org/3/library/smtplib.html) · [Windows Task Scheduler action fields](https://learn.microsoft.com/en-us/windows/win32/taskschd/execaction)

## What the map sends

I chose a ZIP search so visitors can look up an area without sharing their device location. [zipcodes](https://pypi.org/project/zipcodes/) provides coordinates from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Searching sends the approximate ZIP center and radius to [Private.coffee Overpass](https://overpass.private.coffee/). The app queries fuel locations contributed to [OpenStreetMap](https://www.openstreetmap.org/copyright). CARTO supplies map tiles.

Distances are straight lines from the ZIP center. Coverage depends on local mapping, and the map has no station prices. Live results are cached for one hour per session.

The public demo opens with a [two-station example](data/raleigh_stations.json) for ZIP 27601, collected on December 28, 2026. It uses [this node](https://www.openstreetmap.org/node/14525406402) and [this way](https://www.openstreetmap.org/way/612773421) from © OpenStreetMap contributors, available under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). I kept the example because the live provider can be busy. If a Raleigh search fails, the demo labels the saved one-mile view. Searches for other ZIP codes never substitute these stations.

[Back to the project](README.md) · [Code walkthrough](NOTES.md)
