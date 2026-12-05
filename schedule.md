# Schedule

Nobel Prizes are announced once a year (around early October), so this
pipeline does not need to run in real time. It runs on two cadences:

## 1. Routine cadence (most of the year)

**Monthly**, on the 1st of each month, 09:00 UTC:

```
python -m src.pipeline
```

This re-verifies every raw snapshot (SHA-256 against `data/raw/MANIFEST.csv`),
re-runs cleaning, transformation, integration, validation and publishing,
and overwrites `data/final/nobel_final.csv` only if validation passes.

## 2. Announcement-season cadence (late September - mid October)

**Weekly** during this window, so a new laureate list is picked up within
days instead of waiting for the next monthly run. Same command as above.

## Scheduling it

**Windows (Task Scheduler)** - from an elevated PowerShell:

```powershell
$action  = New-ScheduledTaskAction -Execute "python" -Argument "-m src.pipeline" -WorkingDirectory "<path to NobelScope>"
$trigger = New-ScheduledTaskTrigger -Monthly -DaysOfMonth 1 -At 9am
Register-ScheduledTask -TaskName "NobelScope-MonthlyPipeline" -Action $action -Trigger $trigger
```

For the announcement-season window, register a second task with
`New-ScheduledTaskTrigger -Weekly -At 9am`, active only late September
through mid October (set the trigger's start/end boundary, or just
disable/enable the task by hand for that one window each year).

**Linux/macOS (cron)** - monthly plus a weekly entry for the season:

```cron
0 9 1 * *      cd /path/to/NobelScope && python -m src.pipeline
0 9 * 9-10 1   cd /path/to/NobelScope && python -m src.pipeline
```

## If a run fails

The pipeline stops at the first failing stage and logs it to
`logs/pipeline.log` (UTC timestamps, one line per stage start/success/failure).
Each network-facing stage (`src/api_fetch.py`, `src/role1.py`) already retries
transient failures on its own: 3 attempts with a 1.5s backoff and a
25s timeout per request (see `config.yaml` -> `network`), so a short-lived
network blip does not need a manual retry.

If a run still fails after that:

1. Read the last lines of `logs/pipeline.log` to find which stage and
   which exception.
2. If a single source is down (Nobel API, World Bank, or Wikipedia),
   retry just that source once it is back:
   `python -m src.role1 capture --source SOURCE --refresh`
3. Re-run `python -m src.pipeline`. Validation will refuse to publish
   (it won't touch `data/final/`) until every check in
   `reports/validation_report.md` passes, so a bad run never silently
   overwrites the last good `nobel_final.csv`.
4. If the failure is in the data itself (not a network issue), it needs
   a person, not a retry - open `reports/validation_report.md` to see
   which check failed and route it to the stage that owns that data.
