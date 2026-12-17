"""Run scripts/backup.py once a day, forever, with no cron/systemd needed.

Intended to run as its own long-lived process -- the `backup` service in docker-compose.yml, or
`python scripts/backup_scheduler.py &` (or a systemd unit, see docs/DEPLOYMENT.md) on a plain
host. Logs each run to stdout, so `docker logs <container>` (or your process manager) is the
whole backup history; there's no separate log file to go check.
"""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backup import DEFAULT_KEEP, run_backup

DEFAULT_HOUR_UTC = 3


def _seconds_until_next_run(hour_utc: int) -> float:
    now = datetime.now(timezone.utc)
    target = now.replace(hour=hour_utc, minute=0, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


def main() -> None:
    hour_utc = int(os.environ.get("LEAD_EXTRACTOR_BACKUP_HOUR_UTC", DEFAULT_HOUR_UTC))
    keep = int(os.environ.get("LEAD_EXTRACTOR_BACKUP_KEEP", DEFAULT_KEEP))
    print(f"Backup scheduler started -- daily at {hour_utc:02d}:00 UTC, keeping the last {keep} backups.", flush=True)
    while True:
        wait_seconds = _seconds_until_next_run(hour_utc)
        print(f"Next backup in {wait_seconds / 3600:.1f}h.", flush=True)
        time.sleep(wait_seconds)
        try:
            destination = run_backup(keep)
            print(f"[{datetime.now(timezone.utc).isoformat(timespec='seconds')}] Backup OK -> {destination}", flush=True)
        except Exception as exc:
            print(f"[{datetime.now(timezone.utc).isoformat(timespec='seconds')}] Backup FAILED: {exc}", flush=True)


if __name__ == "__main__":
    main()
