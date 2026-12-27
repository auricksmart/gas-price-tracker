# Gas Price Tracker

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
