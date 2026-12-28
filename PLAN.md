# Gas Price Tracker plan

Work from top to bottom. Check an item only after running it. Each numbered step includes its tests, a headless Streamlit startup check, an interview note in NOTES.md and a local Git commit. See DECISIONS.md for assumptions and sources.

## Preparation

- [x] Create this checklist first, start a local Git repository, and check the Windows tools.
- [x] Read the current EIA API v2 docs, confirm the weekly retail gasoline route, query, response, coverage and North Carolina.
- [x] Read current Streamlit design guidance before building the UI and record the design choices.
- [x] Create and activate .venv, pin dependencies, ignore local files, and supply a safe .env.example.
- [x] Set up a repeatable test and headless startup check. Use local sample data and mocked HTTP calls. Never require a real key.

## Features in order

- [x] 1. Fetch weekly prices, validate the response, handle errors, and cache with a unique SQLite upsert. Supply sample_data.csv and label sample mode.
- [x] 2. Build the themed dashboard with latest price, weekly change, 4- and 52-week averages, a history chart, and date controls.
- [x] 3. Compare several supported areas on one chart.
- [x] 4. Explain a fill-up recommendation using the recent average and trend.
- [x] 5. Estimate prices 1 to 4 weeks ahead and explain the uncertainty.
- [x] 6. Save fill-ups with date, gallons, unit price and odometer. Show costs, MPG and cost per mile over time.
- [x] 7. Calculate trip fuel cost from distance, efficiency and the current price.
- [x] 8. Manage area targets. Check fresh prices in check_alerts.py and test SMTP without sending mail. Document Windows scheduling.
- [x] 9. Export price history and fill-ups as CSV.
- [x] 10. Evaluate a locations-only Overpass map after steps 1-9 pass. Add and test it if practical.
- [x] Evaluate useful portfolio extras and record the choices and verification.
- [x] Review wide and narrow layouts, offline messages and empty states.
- [x] Write the README with background, EIA limitations, PowerShell setup, keys, tests, scheduling, screenshot slots, learning notes and deployment.

## Definition of done

- [x] pytest passes without failures, including math, persistence and mocked alerts.
- [x] streamlit run app.py starts and all pages run in sample and mocked API modes.
- [x] Features 1-9 work. The optional map has a recorded outcome.
- [x] Only Python and configuration for the UI. No hand-written JavaScript, CSS, HTML or unsafe HTML.
- [x] No secrets in Git. .env.example, .gitignore and pinned requirements.txt are present.
- [x] README.md covers every requested topic.
- [x] PLAN.md, DECISIONS.md and NOTES.md are current.
- [x] Git history has a clean sequence of small feature commits.
- [x] Deliver a short report covering setup, tests and remaining personal steps.

## Verification record

Each feature commit followed a passing pytest run and an HTTP 200 / health check with a temporary headless server. The passing test counts after steps 1–10 were 26, 33, 36, 44, 52, 67, 71, 82, 86 and 95. The navigation and layout pass took the suite to 99.

The six pages also ran in a real headless browser with sample data and with mocked EIA and Overpass responses. Checked desktop and phone widths, a tablet dashboard, receipt entry, date selection and all three downloads. Checked dry-run delivery with temporary saved targets and no email. A real key and SMTP credentials were intentionally not required. No Windows task was installed.

## Release checks

- [x] The original release passed 99 tests and pip check in both Windows environments.
- [x] After the EIA fix, 105 tests passed. From a different launch directory, verified an automatic live request, a cached rerun and a manual refresh. Both requests returned HTTP 200 with 29 areas.
- [x] The clean install started with `streamlit run app.py`. All six routes returned HTTP 200. Existing sample and mocked API browser checks cover the same application code.
- [x] The active Git history and source passed the credential, personal email and prohibited UI code scans. The original private email was removed from commit metadata before publication.
- [x] All eight pinned dependencies match imports. Verified the environment template, Windows line endings, ignore rules and archive exclusion.
- [x] Checked the README topics, setup commands, AI assistance credit, local links, four PNG files and 15 external destinations.
- [x] The portable ZIP contains only the 49 tracked files under one project folder. Checked its contents and CRCs. It excludes credentials, databases, caches, Git metadata and the virtual environment.
- [x] Confirmed a clean Git working tree and checked the individual feature commits. Updated the decision log and interview notes.

## Handoff

All six pages are ready to run in sample mode. From the activated environment run `streamlit run app.py` or `pytest`. The README covers the optional EIA key, publishing to GitHub and Streamlit Community Cloud, and scheduling local alerts. Add your own name and project link before sharing the portfolio.
