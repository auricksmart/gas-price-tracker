# Gas Price Tracker

A 19¢ difference sounds small at the pump. On a 12-gallon fill-up, it’s $2.28. I built this tracker to put weekly price changes in dollars and see how much my car’s fuel economy matters on a trip.

**[Open the live demo](https://auricksmart-gas-prices.streamlit.app/)** · [How it works](NOTES.md) · [Design decisions](DECISIONS.md) · [Tests](tests) · [Run locally](#run-it-on-windows)

[![Dashboard showing Lower Atlantic sample prices, a year of history and a one-week estimate](docs/screenshots/dashboard.png)](https://auricksmart-gas-prices.streamlit.app/)

## Try it with the sample data

The public demo uses fictional prices for 29 U.S. areas. You can try all six pages without a key or an account. Each visitor gets a temporary receipt log and alert list.

- **Compare areas.** Choose Lower Atlantic and Gulf Coast. The last sample week shows `$2.800` and `$2.610` per gallon. Change the date range to see where the gap was widest.
- **Fill-up log.** Click **Try example receipts** in the demo. One of the three stops was a partial fill. The car traveled 300 miles on 10 gallons, so the log shows 30 MPG.
- **Trip cost.** Turn on **Use my logged fuel economy**. A 120-mile drive at 30 MPG takes 4 gallons. At `$2.80` per gallon, it costs `$11.20`. Try a round trip or split it with a passenger.
- **Price alerts.** Set a target and check whether the latest sample price qualifies. Email is disabled in the demo.
- **Stations.** View the one-mile Raleigh example or search a U.S. ZIP code. Live searches use OpenStreetMap and depend on the availability of its Overpass service. The map shows locations only.

## What I learned

The most useful part of the forecast was giving it something simple to beat. I fitted a line to the last eight weekly prices and compared it with carrying the latest price forward. Each prediction uses only information available that week.

In **Dashboard**, select **Lower Atlantic**, choose **4w** under **Price estimate**, then open **Method and past accuracy**. For 26 forecasts in the fictional data, the trend missed by **13.2¢/gal** on average. Keeping the price flat missed by **11.0¢/gal**. That’s why I show both errors alongside the estimate. [See the calculation](forecast.py).

I also learned to treat a missing survey as a gap. If I simply dropped that week, the dashboard could describe a two-week price change as a one-week change. [See the weekly calculations](analysis.py).

## Run it on Windows

Open PowerShell in the folder that contains `app.py` and `requirements.txt`. I tested this with [Python 3.14](https://www.python.org/downloads/windows/).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed in PowerShell. **Ctrl+C** stops the server. On later runs, activate the environment and run the last command. If PowerShell blocks activation, use `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe -m streamlit run app.py`.

| Entry point | Prices | Receipts and targets |
| --- | --- | --- |
| [app.py](app.py) | Weekly EIA reports with a key, sample prices without one | Stored locally in SQLite for one vehicle |
| [streamlit_app.py](streamlit_app.py) | Fixed fictional sample | Temporary for each browser session, with email disabled |

## Live prices and coverage

Get a free [EIA API key](https://www.eia.gov/opendata/register.php) by email. In the project folder, create a private copy of the template once.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
notepad .env
```

Set `EIA_API_KEY` in **`.env` beside `app.py`** and restart the local app. Keep [the template](.env.example) blank. Git ignores the private file and database. The first price page checks EIA automatically. **Refresh data** checks again. If EIA is unavailable, the page identifies saved reports or fictional samples.

The [EIA weekly survey](https://www.eia.gov/petroleum/gasdiesel/gas_proc-methods.php) reports **area averages** for regular gasoline, including taxes. For North Carolina the closest series is Lower Atlantic, which covers six states. A station’s sign can show a different price. [Coverage and data sources](DECISIONS.md)

## Tests

Run either command from the activated environment. The second includes the tests and a temporary local server health check.

```powershell
pytest -q
python tools/verify.py
```

The [tests](tests) use temporary databases, simulated HTTP responses and a fake mail server. They cover missing reports, failed refreshes, partial tanks, forecast errors and isolation between visitors.

## Price alerts on Windows

1. Run the personal app, save a target on **Price alerts** and close Streamlit if you like. In the private `.env` set your EIA key, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` and `ALERT_TO`. Use an app password if required by your provider. Leave `PUBLIC_DEMO=false`.
2. Run this preview in PowerShell. It sends no mail. The next three lines print the paths for Task Scheduler.

   ```powershell
   python check_alerts.py --dry-run
   (Resolve-Path .\.venv\Scripts\python.exe).Path
   (Resolve-Path .\check_alerts.py).Path
   (Get-Location).Path
   ```

3. In **Task Scheduler → Create Task**, add a daily trigger and a **Start a program** action. Use the paths above in order.

   | Field | Value |
   | --- | --- |
   | Program/script | Full path to the virtual environment’s Python executable |
   | Add arguments | Full path to `check_alerts.py` in quotes, followed by ` --dry-run` |
   | Start in | Project folder without quotes |

4. Select **Do not start a new instance**, save and run once. Check for result `0x0`. Remove `--dry-run` only when ready to send mail. The checker requires a fresh EIA report and remembers the last emailed week for each area.

## Deploy a demo on Streamlit Community Cloud

Push the tracked files to GitHub. In [Streamlit Community Cloud](https://share.streamlit.io/), choose **Create app**, select the public GitHub repository and `main`, and enter **`streamlit_app.py`**. Choose Python 3.14 in Advanced settings. Leave Secrets empty and deploy. [Deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

For a quick privacy check, load the example receipts, then open the demo in a separate browser session. The second log should be empty. Keep the personal app and email checker on your own computer.

## Screenshots

[Area comparison](docs/screenshots/comparison.png) · [Receipts and fuel economy](docs/screenshots/receipts.png) · [Phone view](docs/screenshots/phone.png)

## Project credit

I built this project with help from OpenAI Codex. I chose the features and reviewed the results. Codex helped me write the Python code, tests and documentation, and debug the EIA connection on Windows.

[auricksmart](https://github.com/auricksmart) · [Project repository](https://github.com/auricksmart/gas-price-tracker)
