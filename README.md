# Gas Price Tracker

**[Try the app](https://auricksmart-gas-prices.streamlit.app/)** · [Run it on Windows](#run-it-on-windows) · [Use real prices](#live-prices-and-coverage) · [Tests](#tests)

Would you drive an extra 10 miles to get gas if it were 19 cents cheaper per gallon?

I guess it depends on how empty my tank is. If I only needed 3 gallons, I’d save 57 cents. If I needed 12, I’d save $2.28. Now, how much would I spend on gas just getting there and back?

I built this tracker in Python to see how much a change in gas prices would actually cost me. I can compare weekly prices across 29 U.S. areas, log my fill-ups and use the mileage I get from those receipts to figure out how much I’d spend on a trip.

[![The dashboard with a year of sample prices for the Lower Atlantic](docs/screenshots/dashboard.png)](https://auricksmart-gas-prices.streamlit.app/)

## Try it with the sample data

The [public demo](https://auricksmart-gas-prices.streamlit.app/) uses fictional gas prices. You can try it without an API key. Your receipts and price alerts last for your session, and the demo can’t send email.

Where did I get 19 cents from? Open **Compare** and look at the last week of sample prices. The Lower Atlantic averaged \$2.80 a gallon and the Gulf Coast averaged \$2.61. For this example, imagine seeing those two prices at gas stations five miles apart.

Go to **Fill-up log** and click **Try example receipts**.

| Stop | Odometer | Gallons added |
| --- | ---: | ---: |
| Filled the tank | 42,000 | 10 |
| Got a little more gas | 42,120 | 4 |
| Filled the tank again | 42,300 | 6 |

Say I drove 300 miles and put in 6 gallons at the last stop. That would mean I got 50 miles per gallon, right?

What about the 4 gallons I got along the way? The first full tank gave me a starting point. It took 10 gallons altogether to get back to a full tank, meaning I actually got **30 MPG**. That’s why the [fill-up log](fuel_log.py) keeps track of partial fills.

In **Trip cost**, select **Lower Atlantic**, turn on **Use my logged fuel economy** and set **One-way miles** to **5**. Turn on **Include the return trip** to get the 10 extra miles. At $2.80 a gallon, the drive costs about **93 cents** in gas.

So if I only needed 3 gallons, I’d spend 36 cents more by going to the cheaper station. If I needed 12, I’d save about $1.35.

## What I learned

After I figured out how to estimate the price of gas four weeks from now, I had another question. Would I have gotten closer on average if I had just guessed it’d stay the same?

On the **Dashboard**, choose **Lower Atlantic**, select **4w** under **Price estimate** and open **Method and past accuracy**. For each past forecast, I used eight weeks of prices to [estimate the trend](forecast.py). Then I looked at what gas actually cost four weeks later. That way I could test my prediction using only what I would’ve known at the time.

Over 26 forecasts in the sample data, my estimates were off by **13.2 cents per gallon** on average. Guessing the price would stay the same was off by **11 cents**. I kept both results on the dashboard so you can see for yourself how well the estimate holds up for different areas and time periods.

I also learned how easy it is to make a weekly comparison misleading. Say one area reported its price this Monday and another last reported a week ago. If I compared the latest price for each, I’d be comparing two different weeks. [Compare](pages/compare.py) uses the most recent Monday all the selected areas have in common.

## Screenshots

[Compare areas](docs/screenshots/comparison.png) · [Fill-up log](docs/screenshots/receipts.png) · [Phone view](docs/screenshots/phone.png)

## Run it on Windows

Download and unzip the project or clone it from GitHub. In File Explorer, open the folder with `app.py` and `requirements.txt`, type `powershell` in the address bar and press Enter. I tested this with [Python 3.14](https://www.python.org/downloads/windows/).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local link PowerShell prints. Press **Ctrl+C** to stop the app. The next time you open PowerShell in this folder, you only need the second and fourth commands.

If PowerShell blocks activation, use `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe -m streamlit run app.py` after creating the environment.

## Live prices and coverage

The copy on Streamlit runs [streamlit_app.py](streamlit_app.py), which always uses sample prices. Running [app.py](app.py) on your computer lets you use the latest weekly reports from the U.S. Energy Information Administration (EIA) and saves your receipts and targets locally in SQLite.

Sign up for a free [EIA API key](https://www.eia.gov/opendata/register.php). Once you get the email, stop the app and run these commands in the same PowerShell window.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
notepad .env
```

Paste your key after `EIA_API_KEY=` in **`.env`**, save it and run `streamlit run app.py` again. Git ignores `.env`. Anyone can read [`.env.example`](.env.example), so leave the key blank there.

The dashboard checks EIA automatically. **Refresh data** checks again. If the request fails, the app explains why. It shows saved reports if it has any and labels the prices as sample data if it doesn’t.

The [weekly survey](https://www.eia.gov/petroleum/gasdiesel/gas_proc-methods.php) gives **area averages** for regular gasoline, including taxes. For example, I can’t look up a separate price for North Carolina in [this dataset](https://www.eia.gov/dnav/pet/pet_pri_gnd_a_epmr_pte_dpgal_w.htm). It’s one of [six states in the Lower Atlantic](https://www.eia.gov/petroleum/weekly/includes/padds.php). **Stations** shows where nearby gas stations are. To use a price you saw at a specific station, choose **Enter a different pump price** in **Trip cost**.

## Tests

In PowerShell with the virtual environment active, run `pytest -q`. To run the same tests and check that Streamlit starts, run `python tools/verify.py`.

The [tests](tests) use temporary databases and simulate API requests and email delivery. They check things like whether a [forecast uses future prices by accident](tests/test_forecast.py) and whether [one visitor can see another visitor’s receipts](tests/test_navigation.py).

## Price alerts on Windows

I wanted to be able to close the app and still get an email if gas dropped below a certain price. [The alert checker](check_alerts.py) runs separately. It needs a fresh EIA report and only emails me once per area for each week that meets my target.

1. In the local app, save a target under **Price alerts**. The checker looks for a weekly average at or below that amount.
2. In your private `.env`, leave `PUBLIC_DEMO=false` and fill in `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` and `ALERT_TO`. Use an app password if your email provider requires one.
3. In PowerShell with the virtual environment active, preview the alerts without sending email. The last three commands print the paths you’ll need.

   ```powershell
   python check_alerts.py --dry-run
   (Resolve-Path .\.venv\Scripts\python.exe).Path
   (Resolve-Path .\check_alerts.py).Path
   (Get-Location).Path
   ```

4. In **Task Scheduler**, choose **Create Task**, add a daily trigger and select **Start a program**. Use the three paths in order.

   | Field | What to enter |
   | --- | --- |
   | Program/script | The first path, ending in `python.exe` |
   | Add arguments | The second path in quotes, followed by a space and `--dry-run` |
   | Start in | The project folder, without quotes |

5. Under **Settings**, choose **Do not start a new instance**. Save the task, run it once and look for `0x0` under **Last Run Result**. Remove `--dry-run` from the arguments when you’re ready to send email.

## Deploy a demo on Streamlit Community Cloud

Push the project to a public GitHub repository. On [Streamlit Community Cloud](https://share.streamlit.io/), click **Create app** and select your repository and the `main` branch. Set the main file to `streamlit_app.py`, choose Python 3.14 under **Advanced settings**, leave **Secrets** empty and deploy.

## Where the map comes from

I saved [two stations in Raleigh](data/raleigh_stations.json) so you can still try the map when the search service is busy. The one-mile example for ZIP code 27601 includes [Shell on South Blount Street](https://www.openstreetmap.org/node/14525406402) and [Exxon on New Bern Avenue](https://www.openstreetmap.org/way/612773421). I saved the records on December 28, 2026. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).

For a new search, [zipcodes](https://pypi.org/project/zipcodes/) looks up the center of the ZIP code locally using [GeoNames](https://www.geonames.org/) data ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The app sends that approximate location and the search radius to [Private.coffee’s Overpass service](https://overpass.private.coffee/). CARTO supplies the map tiles.

---

I chose the features, wrote the code, and reviewed results. Codex helped me write tests, debug the code, and write documentation.

[auricksmart](https://github.com/auricksmart)
