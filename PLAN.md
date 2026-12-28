# Project scope and release checks

I started with weekly gas prices and added receipts because a price per gallon only tells half the story. The same trip costs more in a car that uses more fuel. The project connects those two pieces while keeping the data small enough to run on a laptop.

## What the app covers

| Area | What I wanted to be able to check |
| --- | --- |
| Dashboard and comparison | Is the current price unusual for this area, and what would a tank cost somewhere else? |
| Fill-up log and trip cost | What MPG do my receipts imply, and how much fuel should I budget for a drive? |
| Alerts | Has a fresh weekly report reached my target, and have I already received an email for it? |
| Station map | Where are nearby stations, and how far are they from the center of a ZIP code? |

## Release checks

- Run `python tools/verify.py` for the offline tests and local server health check.
- Open the public entry point with `streamlit run streamlit_app.py`. Confirm the dashboard identifies sample data, that the receipt example gives 30 MPG and that a second session has an empty log and alert list.
- Check the personal entry point separately. With a local key, verify the EIA badge, a fresh request and the manual refresh. Without a key, verify the sample label.
- Inspect the staged files, commit metadata and history for credentials and personal data. Keep local settings, databases and environments out of Git.
- Verify the [public demo](https://auricksmart-gas-prices.streamlit.app/), screenshot paths and CSV source labels.

## Limits I would revisit

The log assumes one vehicle. Supporting two would require a vehicle identifier on every receipt, separate odometer validation and an explicit choice of vehicle on the trip page. Simply adding a name to the form would mix mileage from different cars.

The weekly model is deliberately small. Before changing it, I would compare a new version against the same no-change baseline on a longer history of real reports.

[Project overview](README.md) · [Implementation notes](NOTES.md) · [Design decisions](DECISIONS.md)
