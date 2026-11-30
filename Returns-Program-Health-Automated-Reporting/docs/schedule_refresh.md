# Weekly Refresh Schedule (planned design, not set up)

**Nothing is scheduled.** The scripts in `src/schedule/` are examples written for this project. They have never been registered or run on a Task Scheduler or cron.

What runs today, by hand:

- `python src/run_wbr.py --week <Monday>` writes the Excel WBR, the PDF and the query CSVs for that week. It does not rewrite the dashboard CSVs.
- `python src/run_all.py` rebuilds everything, including the dashboard CSVs in `dashboard/` and the design preview image.

Because the WBR is one command, scheduling it would be a single job. This is the planned timeline:

| Step | Planned time (local) | What would happen |
|---|---|---|
| Source load | Sunday by 23:59 | Daily returns, shipments and the tracker exports land in `data/raw/` |
| Tracker cut-off | Friday 17:00 | Initiative owners update status, % complete and forecast dates |
| Pipeline | Monday 06:00 | `src/schedule/run_wbr_weekly.ps1` computes last week's Monday, rebuilds the database, runs `sql/01-10`, writes the Excel WBR and the PDF. It does not write the dashboard CSVs; that needs `run_all.py` or a small export step calling `make_dashboard.py` |
| BI refresh | Monday 07:00 | Not built. A Tableau extract refresh or QuickSight SPICE refresh would run here (design in `dashboard/dashboard_spec.md`) |
| Pre-read | Monday 08:00 | PDF and workbook would be sent to WBR attendees (no sending is set up) |
| Review | Tuesday | WBR meeting |

## Windows Task Scheduler (example, not registered)

```
powershell -ExecutionPolicy Bypass -File src\schedule\register_wbr_task.ps1
```

Run as written, this would register "Returns WBR weekly refresh" (weekly, Monday 06:00, one retry after 60 minutes, 30-minute limit). The equivalent `schtasks` one-liner is in that script. The wrapper would write logs to `reports\logs\wbr_<week>.log`. A failed run returns a non-zero exit code, which would show as the task's Last Run Result and could trigger an alert.

## cron (Linux/macOS, example, not installed)

See `src/schedule/crontab.example`:

```
0 6 * * 1  cd /opt/returns-wbr && WEEK=$(date -d "last monday" +\%F) && .venv/bin/python src/run_wbr.py --week "$WEEK" --rebuild >> reports/logs/wbr_cron.log 2>&1 || echo "WBR failed for $WEEK" | mail -s "WBR refresh failed" returns-analytics@example.com
```

## Failure handling (in `run_wbr.py`)

- A non-Monday or out-of-range `--week` exits with an error before writing anything.
- If the KPI summary query returns no rows for the week, the run stops and the previous week's artifacts stay in place.
- The data-quality log (`data/processed/data_quality_log.csv`) is rewritten every run. Review it if row counts change more than 5% week over week.

Again: the schedule scripts are examples. They have never been registered or run on any scheduler.
