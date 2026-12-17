"""Create a timestamped zip backup of the app's data and prune old ones.

Reuses the exact same archive format the Settings > Data archive > "Download data archive"
button produces, so any backup this writes can be restored again from that same Settings panel.

Usage:
    python scripts/backup.py                  # one-off backup, default retention
    python scripts/backup.py --keep 30         # override how many backups to keep

Where backups go, in order of preference:
    1. LEAD_EXTRACTOR_BACKUP_DIR, if set (e.g. /backups inside the `backup` Docker service)
    2. a "lead-extractor-backups" folder next to the data folder itself -- deliberately a
       sibling, not a subfolder, of LeadData, so a backup never gets swept into gaining its own
       backups archive next time this runs.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.backups import create_data_archive
from services.storage import load_settings

DEFAULT_KEEP = 14
BACKUP_FILENAME_PREFIX = "lead-extractor-backup-"


def backup_dir() -> Path:
    raw = os.environ.get("LEAD_EXTRACTOR_BACKUP_DIR", "").strip()
    if raw:
        path = Path(raw).expanduser()
    else:
        path = Path(load_settings()["data_path"]).parent / "lead-extractor-backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_backup(keep: int) -> Path:
    settings = load_settings()
    destination = backup_dir() / f"{BACKUP_FILENAME_PREFIX}{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.zip"
    create_data_archive(settings, destination)
    _prune_old_backups(destination.parent, keep)
    return destination


def _prune_old_backups(folder: Path, keep: int) -> None:
    existing = sorted(folder.glob(f"{BACKUP_FILENAME_PREFIX}*.zip"), key=lambda p: p.name, reverse=True)
    for stale in existing[max(keep, 0):]:
        stale.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--keep", type=int, default=int(os.environ.get("LEAD_EXTRACTOR_BACKUP_KEEP", DEFAULT_KEEP)),
        help=f"how many backup archives to keep (default: {DEFAULT_KEEP})",
    )
    args = parser.parse_args()
    destination = run_backup(args.keep)
    print(f"Backup written to {destination}")


if __name__ == "__main__":
    main()
