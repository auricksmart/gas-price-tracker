# Design decisions

## What one price means

The tracker uses U.S. regular gasoline, all formulations, at retail. Mixing grades or adding diesel would make side-by-side lines misleading. EIA surveys Monday prices including taxes and typically publishes on Tuesday. An observation date is the survey date. It represents an area average, so a nearby pump can differ.

I checked the [v2 technical documentation](https://www.eia.gov/opendata/documentation.php), [weekly API browser](https://www.eia.gov/opendata/browser/petroleum/pri/gnd?data=value&facets=series&frequency=weekly&series=EMM_EPMR_PTE_SNY_DPG%3B), [regular price table and history links](https://www.eia.gov/dnav/pet/pet_pri_gnd_a_epmr_pte_dpgal_w.htm) and [survey methodology](https://www.eia.gov/petroleum/gasdiesel/gas_proc-methods.php) on December 27, 2026. The GET route is `https://api.eia.gov/v2/petroleum/pri/gnd/data/`. It takes `api_key`, `frequency=weekly`, `data[0]=value`, series facets, date bounds and a period sort. The JSON rows in `response.data` include `period`, `duoarea`, `series`, `value` and `units`. Numeric values can be strings.

The table has 29 series for this grade. There is one national series, nine regional entries, nine states and ten cities. The history links give the exact area codes, including R1Z for Lower Atlantic. North Carolina has no state entry here. The [EIA district definitions](https://www.eia.gov/petroleum/weekly/includes/padds.php) place it in Lower Atlantic (PADD 1C) with Florida, Georgia, South Carolina, Virginia and West Virginia. No station prices are scraped.

## Streamlit research

I used the official [theme configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml), [columns](https://docs.streamlit.io/develop/api-reference/layout/st.columns), [containers](https://docs.streamlit.io/develop/api-reference/layout/st.container), [metric](https://docs.streamlit.io/develop/api-reference/data/st.metric), [Altair](https://docs.streamlit.io/develop/api-reference/charts/st.altair_chart) and [caching](https://docs.streamlit.io/develop/concepts/architecture/caching) guides. Their guidance favors shallow columns, content that wraps on small screens and explicit limits on shared data caches. The design uses native widgets, a small palette, readable units, stretch-width plots and short explanations beside the numbers. Private records stay out of Streamlit's shared cache.

## Data and test boundaries

- An EIA key is optional. The public workbook and bulk index were inaccessible during development, so the sample is deliberately fictional. A fixed seed and a seasonal curve give 156 weeks for every area. Run `python -m tools.make_sample` to reproduce the CSV. Sample rows never enter the live table.
- One call asks for the exact 29 series over the last 156 weeks. Even counting both endpoints gives at most 4,553 rows, below the 5,000-row limit. Older live weeks accumulate in SQLite. A refresh can pick up EIA corrections to an existing week.
- Check EIA when the first price page opens in a session so an earlier failure cannot hide a corrected key. Reuse the cache for six hours after success or 15 minutes after failure. **Refresh data** bypasses both intervals. Only fixed, safe errors are saved because the request URL contains the key.
- On Windows the EIA connection uses [system trust](https://docs.python.org/3/library/ssl.html#ssl.SSLContext.load_default_certs) to support locally trusted HTTPS inspection. Certificate and hostname verification stay enabled. A configured CA bundle takes precedence.
- Pytest's normal system temp directory was inaccessible on this Windows installation. Tests use a dedicated, ignored `.pytest_tmp` folder and a fresh database per test. The network is blocked inside the suite. Streamlit AppTest executes the Python page, while a separate headless check verifies that the HTTP server starts and stops.

## Dashboard

- Start in Lower Atlantic to make the North Carolina example easy to find. Offer only areas present in the loaded data. Always label the survey date, units and sample status.
- Both averages include the latest week. Display a dash if a needed observation is missing. Show the weekly change in cents per gallon, where a tenth of a cent corresponds to EIA's third decimal place.
- Native wrapping metrics fit two across on a 390-pixel screen. Compact range buttons use `w` for weeks. A calendar handles arbitrary inclusive dates. The theme sets ink, teal, borders and built-in sans-serif fonts through TOML. A wide page with a capped inner width keeps charts readable on large monitors.

## Comparing areas

Limit the chart to six lines so colors stay distinguishable. A 12-gallon example makes the size of the price gap concrete. A missing survey can make one area's latest date older than another's, so the table uses a shared date in the selected window.

## Fill-up guidance

A price 3¢ or more below the four-week mean gets priority. Otherwise a two-week change of at least 2¢ in either direction drives the suggestion. These are small, illustrative cutoffs to avoid reacting to tiny movements. They are not estimated from past results. The app suppresses guidance for missing inputs and for live prices over ten days old, allowing for the weekly reporting delay.

## Forecast and extra accuracy check

The estimate starts at the latest price, so a fitted intercept does not introduce a jump at week zero. Eight weeks smooth some noise while keeping the calculation easy to reproduce. Stop at four weeks and withhold nonpositive estimates. The walk-forward check compares mean absolute errors with a no-change baseline over up to 26 target weeks. Both methods use the same dates. A simple model can lose to that baseline. Sample-mode results describe fictional data only.

## Receipts and privacy

- One log represents one vehicle. Increasing odometers allow backdated entries and several stops on one day. Allow edits and confirmed removal so a typo can be fixed. A partial tank counts toward the next completed interval. Overall MPG is total eligible miles divided by total eligible gallons. Unfinished intervals affect total spending only.
- Each receipt cost is rounded to cents with decimal half-up rounding. Unit prices keep three decimal places.
- Local SQLite is intended for a single household or student. A public portfolio needs separation between visitors. `PUBLIC_DEMO=true` isolates personal tables in temporary per-session files. Export any records you need before leaving.

## Trip estimates

Show fuel only. A traveler split and the cost of a 10¢ price increase turn the estimate into a planning tool. Manual pricing keeps it usable if the first live request fails. Logged fuel economy is opt-in because a trip may use another car.

## Alert delivery

- Combine eligible areas into one message for a single configured recipient. The checker requires fresh EIA data, even if the dashboard has cached prices. The target comparison is inclusive. Editing a target retains its last emailed week.
- A brief write transaction serializes competing checks through delivery. As with any email plus database design, a process crash after SMTP accepts the message and before SQLite commits could allow a retry. The scheduler instructions also avoid overlapping instances.
- No account credentials or real deliveries were needed for development. Test doubles cover both [STARTTLS and SMTP over TLS](https://docs.python.org/3/library/smtplib.html). Connections use a [default certificate-checking TLS context](https://docs.python.org/3/library/ssl.html#ssl.create_default_context). Public demo mode disables scheduled delivery.

## CSV format

Write UTF-8 with a byte order mark for Windows spreadsheet compatibility. Use ISO dates and numeric prices without dollar signs, with units in the headers. Missing surveys are excluded. Unknown mileage remains blank. The current chart filters define price exports, while the log export contains all receipts in odometer order.

## Optional station search

After the nine required features passed, I chose a ZIP search instead of automatic location detection. [zipcodes](https://pypi.org/project/zipcodes/) includes coordinates from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No geocoder receives the ZIP. A search sends its approximate center and radius to the [Private.coffee Overpass instance](https://overpass.private.coffee/), whose operator explicitly permits applications.

The [Overpass query](https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL) uses `amenity=fuel` and a radius of up to five miles. Requests are user-initiated and cached for one hour per session. Results show locations and straight-line distances only. The [OpenStreetMap credit](https://www.openstreetmap.org/copyright) is visible alongside the [native Streamlit PyDeck chart](https://docs.streamlit.io/develop/api-reference/charts/st.pydeck_chart), which loads CARTO tiles. Tests use fake Overpass responses. No third-party search is needed at startup.

## Packaging and publication

- Keep Python source, Markdown and configuration in LF format on Windows and Linux. Git treats PNG screenshots as binary. The existing PowerShell commands work with these settings.
- Build `gas-price-tracker.zip` with `git archive` in the parent folder. Only committed files belong in the download. The ignore rule also covers local copies. Keep the local repository for GitHub so the feature history travels with the code.
- Before publication, the unpublished commits were rebuilt with a project-only email placeholder because the original Git identity exposed a personal address. File trees, author names, dates and messages were checked against the original. Global Git settings were left alone. Use a GitHub-provided private commit email for account attribution if desired.
- The final cleanup changed documentation, packaging and Git metadata only. The earlier clean install, browser checks and screenshots remain applicable. The offline test suite was run once more from the existing virtual environment.
