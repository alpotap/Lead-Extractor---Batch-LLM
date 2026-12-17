"""Tests for scripts/backup.py -- the single-command (and schedulable) backup action."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import backup as backup_script  # noqa: E402  (needs scripts/ on sys.path first)
from services import storage  # noqa: E402


@pytest.fixture
def isolated_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point load_settings() at a throwaway data folder with one real-looking company record,
    the same way test_generic_settings.py isolates SETTINGS_PATH/SECRETS_PATH."""
    settings_path = tmp_path / "settings.json"
    secrets_path = tmp_path / "secrets.json"
    data_path = tmp_path / "LeadData"
    settings_path.write_text(json.dumps({"data_path": str(data_path)}), encoding="utf-8")
    monkeypatch.setattr(storage, "SETTINGS_PATH", settings_path)
    monkeypatch.setattr(storage, "SECRETS_PATH", secrets_path)
    monkeypatch.delenv("LEAD_EXTRACTOR_DATA_PATH", raising=False)

    (data_path / "companies").mkdir(parents=True, exist_ok=True)
    (data_path / "companies" / "acme.json").write_text(
        json.dumps({"company_name": "Acme"}), encoding="utf-8"
    )
    return data_path


def test_run_backup_writes_a_restorable_archive_next_to_the_data_folder(
    isolated_data: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LEAD_EXTRACTOR_BACKUP_DIR", raising=False)

    destination = backup_script.run_backup(keep=14)

    assert destination.exists()
    assert destination.parent == isolated_data.parent / "lead-extractor-backups"
    with ZipFile(destination) as archive:
        assert any(name.endswith("companies/acme.json") for name in archive.namelist())


def test_backup_dir_honors_the_env_var_override(isolated_data: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    override = tmp_path / "wherever-i-want"
    monkeypatch.setenv("LEAD_EXTRACTOR_BACKUP_DIR", str(override))

    destination = backup_script.run_backup(keep=14)

    assert destination.parent == override


def test_old_backups_beyond_the_keep_count_are_pruned(isolated_data: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LEAD_EXTRACTOR_BACKUP_DIR", raising=False)
    folder = backup_script.backup_dir()
    # Named directly (rather than via five real run_backup() calls) so distinct timestamps
    # don't depend on each call landing in a different microsecond.
    for i in range(5):
        (folder / f"{backup_script.BACKUP_FILENAME_PREFIX}2026010{i}-000000-000000.zip").write_bytes(b"")

    backup_script._prune_old_backups(folder, keep=3)

    remaining = sorted(folder.glob(f"{backup_script.BACKUP_FILENAME_PREFIX}*.zip"))
    assert len(remaining) == 3
    # The three most recent (highest-sorting) names survive.
    assert [p.name for p in remaining] == [
        f"{backup_script.BACKUP_FILENAME_PREFIX}2026010{i}-000000-000000.zip" for i in (2, 3, 4)
    ]
