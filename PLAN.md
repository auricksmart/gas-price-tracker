# Gas Price Tracker plan

Work from top to bottom. Check an item only after running it. Each numbered step includes its tests, a headless Streamlit startup check, an interview note in NOTES.md and a local Git commit. See DECISIONS.md for assumptions and sources.

## Preparation

- [x] Create this checklist first, start a local Git repository, and check the Windows tools.
- [x] Read the current EIA API v2 docs, confirm the weekly retail gasoline route, query, response, coverage and North Carolina.
- [x] Read current Streamlit design guidance before building the UI and record the design choices.
- [x] Create and activate .venv, pin dependencies, ignore local files, and supply a safe .env.example.
- [ ] Set up a repeatable test and headless startup check. Use local sample data and mocked HTTP calls. Never require a real key.

## Features in order

- [ ] 1. Fetch weekly prices, validate the response, handle errors, and cache with a unique SQLite upsert. Supply sample_data.csv and label sample mode.
- [ ] 2. Build the themed dashboard with latest price, weekly change, 4- and 52-week averages, a history chart, and date controls.
- [ ] 3. Compare several supported areas on one chart.
- [ ] 4. Explain a fill-up recommendation using the recent average and trend.
- [ ] 5. Estimate prices 1 to 4 weeks ahead and explain the uncertainty.
- [ ] 6. Save fill-ups with date, gallons, unit price and odometer. Show costs, MPG and cost per mile over time.
- [ ] 7. Calculate trip fuel cost from distance, efficiency and the current price.
- [ ] 8. Manage area targets. Check fresh prices in check_alerts.py and test SMTP without sending mail. Document Windows scheduling.
- [ ] 9. Export price history and fill-ups as CSV.
- [ ] 10. Evaluate a locations-only Overpass map after steps 1-9 pass. Add and test it if practical.
- [ ] Evaluate useful portfolio extras and record the choices and verification.
- [ ] Review wide and narrow layouts, offline messages and empty states.
- [ ] Write the README with background, EIA limitations, PowerShell setup, keys, tests, scheduling, screenshot slots, learning notes and deployment.

## Definition of done

- [ ] pytest passes without failures, including math, persistence and mocked alerts.
- [ ] streamlit run app.py starts and all pages run in sample and mocked API modes.
- [ ] Features 1-9 work. The optional map has a recorded outcome.
- [ ] Only Python and configuration for the UI. No hand-written JavaScript, CSS, HTML or unsafe HTML.
- [ ] No secrets in Git. .env.example, .gitignore and pinned requirements.txt are present.
- [ ] README.md covers every requested topic.
- [ ] PLAN.md, DECISIONS.md and NOTES.md are current.
- [ ] Git history has a clean sequence of small feature commits.
- [ ] Deliver a short report covering setup, tests and remaining personal steps.
