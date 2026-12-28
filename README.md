# Gas Price Tracker

Is regular gas cheap for your area this week? What would a 240-mile round trip cost in your own car? This Python and Streamlit app pairs weekly U.S. gasoline prices with a one-vehicle fill-up log so drivers can answer both questions.

![Dashboard showing sample prices for Lower Atlantic with a 52-week chart and one-week estimate](docs/screenshots/dashboard.png)

## Run it on Windows

Open PowerShell in the project folder. The project was tested on 64-bit Python 3.14. Install [Python for Windows](https://www.python.org/downloads/windows/) if needed.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL in the terminal, usually [http://localhost:8501](http://localhost:8501). Stop the server with **Ctrl+C**. For later sessions, activate the existing environment and run just the final command. If only the Windows launcher is installed, use `py -3.14 -m venv .venv` for the first step. If script activation is restricted, use `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe -m streamlit run app.py` directly.

**No key is required for a demo.** The orange sample label identifies 4,524 fictional prices spanning 156 weeks across 29 areas. Sample prices stay separate from the live cache. Local receipts and saved targets persist in either price mode.

## Try it in two minutes

1. In **Dashboard**, choose Lower Atlantic. Try **13w** and **Custom**, then open **Weekly prices**. The chart, table and CSV follow the dates. The headline numbers always use the latest report.
2. In **Compare**, pick up to six areas. Find the cost of 12 gallons on their latest shared survey date. Choose **All** to export the entire available history for the selected areas.
3. In **Fill-up log**, record two full tanks 300 miles apart. With 10 gallons at `$3.30` per gallon on the second receipt, expect `$33.00`, 30 MPG and `$0.110` per mile. A partial purchase is included at the next full tank. You can edit, delete or export receipts.
4. In **Trip cost**, use the recorded MPG or enter a different value. Include the return leg, split costs, or replace the area average with a local pump price.
5. In **Price alerts**, save a target and preview it with `python check_alerts.py --dry-run`. In **Stations**, try ZIP 27601 to find nearby fuel locations. The station search needs internet access.

## Live prices and coverage

Register for a free [EIA API key](https://www.eia.gov/opendata/register.php). EIA emails the key. Make a private configuration file once.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
notepad .env
```

Paste the key after `EIA_API_KEY=` in **`.env` beside `app.py`**, save and restart Streamlit. The tracked `.env.example` is only a template. Check for a hidden `.txt` extension if the key is missing. The app and checker load the same file even when launched from another folder. Keep credentials out of Git, screenshots and command arguments.

The [EIA Open Data API v2](https://www.eia.gov/opendata/documentation.php) supplies regular, all-formulations retail gasoline prices through `/v2/petroleum/pri/gnd/data/`. These are **weekly area averages in U.S. dollars per gallon including taxes**. The [survey](https://www.eia.gov/petroleum/gasdiesel/gas_proc-methods.php) measures Monday prices, generally released Tuesday. An individual pump may charge more or less.

The [regular gasoline table](https://www.eia.gov/dnav/pet/pet_pri_gnd_a_epmr_pte_dpgal_w.htm) includes the United States, nine regional entries, nine states and ten cities. For North Carolina, choose **Lower Atlantic (PADD 1C)**. EIA groups it with five other states and has no separate North Carolina series in this table. [EIA district definitions](https://www.eia.gov/petroleum/weekly/includes/padds.php).

With a key, the first price page in each session automatically requests about three years of data. Older reports stay in `gas_tracker.db`. Use **Refresh data** beside the source label to check again. Within a session the usual interval is six hours after success or 15 minutes after an error.

If EIA rejects the key (401/403) or rate limits requests (429), the page explains why and shows any saved EIA prices. Without saved prices, the dashboard and comparisons use labeled fictional samples and the trip calculator asks for a pump price. `PUBLIC_DEMO` controls private records and email delivery independently of the price source.

## How to read the results

- **Fill-up guidance** uses the signed gap from the four-week mean and the change over two weeks. The page shows the thresholds. Both rolling averages include the latest week. A dash marks an incomplete window.
- **Price estimate** fits a line to eight weeks and extends its slope from the last reported price for one to four weeks. Open **Method and past accuracy** to compare past errors against a no-change baseline. The estimate is uncertain. The app withholds time-sensitive guidance when the live report is over ten days old.
- **Driving costs** use miles between full tanks and all gallons and spending in that interval. The first full tank establishes a baseline. Overall MPG weights the complete intervals by fuel used.
- **Station locations** come from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) through [Private.coffee Overpass](https://overpass.private.coffee/). ZIP coordinates come from [GeoNames](https://www.geonames.org/) via [zipcodes](https://pypi.org/project/zipcodes/). Search sends the ZIP center and radius to Overpass. CARTO provides map tiles. Distances are straight-line estimates, and station coverage can be incomplete. The map supplies no pump prices.

## Tests

```powershell
pytest -q
python tools/verify.py
```

The second command runs the tests and starts a temporary headless server on a free loopback port, checks its health and stops it. Tests use disposable SQLite databases, mocked EIA and Overpass calls, and fake SMTP clients. Streamlit AppTest runs every page with sample data, mocked API data, an offline first visit and a failed refresh with a warm cache.

## Price alerts on Windows

Save a target on **Price alerts**. The app stores one per area. The separate checker can run with Streamlit closed.

1. Put an EIA key and your provider's SMTP settings in the project’s `.env`. Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER` (the sender's email address), `SMTP_PASSWORD` and `ALERT_TO`. Use an app password if required by your provider. Port 587 uses STARTTLS and 465 uses TLS from the start. Leave `PUBLIC_DEMO=false` for local alerts.
2. Preview the matches in PowerShell. A dry run without an EIA key previews fictional prices. A dry run with a key fetches EIA data. Neither sends email or marks an alert as delivered.

   ```powershell
   python check_alerts.py --dry-run
   (Resolve-Path .\.venv\Scripts\python.exe).Path
   (Resolve-Path .\check_alerts.py).Path
   (Get-Location).Path
   ```

3. Open **Task Scheduler** and choose **Create Task**. Name the task *Gas price alerts*. On **Triggers**, choose **New** and pick **Daily** at noon Eastern or an equivalent local time. This covers the usual Tuesday release and holiday changes.
4. On **Actions**, choose **New** and **Start a program**. Use the three paths printed above in order.

   | Field | Value |
   | --- | --- |
   | Program/script | Absolute path to the virtual environment's `python.exe` |
   | Add arguments | Absolute path to `check_alerts.py` in double quotes, followed by ` --dry-run` for the first check |
   | Start in | Absolute project directory without quotes |

5. In **Settings**, choose **Do not start a new instance** for overlap. Save the task, right-click **Run** and check **Last Run Result**. A result of `0x0` means the script completed successfully. Run the same preview in PowerShell to see the matches.
6. To enable delivery, remove only the `--dry-run` argument. Running `python check_alerts.py` now sends one email when a fresh EIA price is at or below its target. Leave the computer online at the scheduled time. No activation step is needed in Task Scheduler.

The checker skips missing areas, refuses stale reports and never emails from a sample or cached price. It remembers each area's last emailed survey week. A failed delivery can be retried. A nonzero exit indicates a problem. Re-run the preview in PowerShell to check the data, then check the provider settings for delivery errors.

See [Microsoft's Task Scheduler action fields](https://learn.microsoft.com/en-us/windows/win32/taskschd/execaction) and [Python's SMTP client documentation](https://docs.python.org/3/library/smtplib.html).

## Deploy a demo on Streamlit Community Cloud

1. Push the project to your own GitHub repository, keeping `app.py`, `requirements.txt`, `.streamlit/config.toml` and `sample_data.csv` at their current paths. Check `git status` first. Keep `.env`, databases, virtual environments and secrets out of the repository.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/), create an app from GitHub, and select your repository, branch and `app.py`.
3. In **Advanced settings**, choose Python 3.14 and set this root-level value in **Secrets** before sharing.

   ```toml
   PUBLIC_DEMO = "true"
   ```

   For a live dashboard, add `EIA_API_KEY` as another quoted root-level value in Secrets. Leave it out for the offline sample. Keep SMTP credentials on your own computer.
4. Deploy. Test with two separate browser sessions. A receipt in one session should stay private to that session. Export any receipts you want to keep.

**Privacy matters.** Default local mode uses one shared SQLite file for a single user. Do not publish it in that mode. Public demo mode gives each session temporary receipts and targets, disables scheduled delivery and shares only the public price cache. Treat cloud storage as temporary. The Windows checker reads the local database on your PC.

See the [deployment walkthrough](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and [secrets guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).

## Screenshots

The dashboard above and these captures use fictional prices and receipts.

[Area comparison](docs/screenshots/comparison.png) · [Fill-up log](docs/screenshots/receipts.png) · [Phone view](docs/screenshots/phone.png)

Additional screenshot placeholders for a live portfolio

- **Live dashboard** — show a recent survey date with the EIA badge.
- **Alert preview** — show the dry run after removing any personal information.

## What I learned

- A unique key on area and week lets the same import run twice and still accept corrected prices.
- Skipping a missing report can make a two-week change look like a one-week change. A regular date index makes the missing week explicit.
- I can test a forecast by hiding future observations and checking what it would have predicted. Comparing it with an unchanged price gives the error a useful reference point.
- Saving raw receipts makes correcting an old odometer reading simpler. The app can recompute every affected interval.

[Interview notes](NOTES.md) · [Design decisions and sources](DECISIONS.md) · [Build checklist](PLAN.md)

## Project credit

I built this project with AI assistance from OpenAI Codex and reviewed the code and results.

**Author** · _Your name_  ·  **Project link** · _Your GitHub or deployed app URL_
