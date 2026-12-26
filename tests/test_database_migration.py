import sqlite3
import subprocess
import sys
from pathlib import Path


def test_database_migration_copies_existing_campaigns(tmp_path: Path):
    repo_root = Path(__file__).resolve().parents[1]
    source = tmp_path / "old.db"
    target = tmp_path / "local" / "campaigns.db"
    with sqlite3.connect(source) as db:
        db.execute("""CREATE TABLE campaigns (
            campaign_id TEXT PRIMARY KEY, campaign_name TEXT NOT NULL, owner TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, latest_version INTEGER NOT NULL,
            storage_path TEXT NOT NULL)""")
        db.execute("""CREATE TABLE versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, campaign_id TEXT NOT NULL,
            version INTEGER NOT NULL, created_at TEXT NOT NULL, editor TEXT NOT NULL,
            yaml_path TEXT NOT NULL, UNIQUE(campaign_id, version))""")
        db.execute("INSERT INTO campaigns VALUES(?,?,?,?,?,?,?)",
                   ("CMP_TEST", "Test", "SDL", "now", "now", 1, r"\\\\server\\share\\Test"))
    result = subprocess.run(
        [sys.executable, str(repo_root / "migrate_database.py"), str(source), "--target", str(target)],
        check=True, capture_output=True, text=True,
    )
    assert "Migrated 1 campaign(s)" in result.stdout
    with sqlite3.connect(target) as db:
        assert db.execute("SELECT campaign_id FROM campaigns").fetchone()[0] == "CMP_TEST"
    assert source.exists()
