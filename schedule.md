# Schedule

Run `python -m src.pipeline` from the project root for an offline Role 1 replay. The command verifies every tracked raw file before producing reports. The final team schedule and recurrence are set by Role 6.

For an acquisition failure, retry the affected source using `python -m src.role1 capture --source SOURCE`. The downloader uses timeouts and bounded retries for temporary network errors. An intentional refresh creates a new dated snapshot. Review the UTC log at `logs/pipeline.log` after a failure.

