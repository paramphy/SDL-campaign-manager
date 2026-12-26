"""Safely migrate the Campaign Manager SQLite database to the configured local path.

Run with the Campaign Manager stopped. The source database is never modified.
"""
from __future__ import annotations

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parent
CONFIG = yaml.safe_load((BASE / "config" / "app_config.yaml").read_text(encoding="utf-8")) or {}
LOCAL = BASE / "config" / "app_config.local.yaml"
if LOCAL.exists():
    CONFIG.update(yaml.safe_load(LOCAL.read_text(encoding="utf-8")) or {})


def resolve_target() -> Path:
    target = Path(str(CONFIG.get("database_path", "data/campaigns.db"))).expanduser()
    return target if target.is_absolute() else (BASE / target).resolve()


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy an existing SDL Campaign Manager SQLite database.")
    parser.add_argument("source", help="Path to the old SQLite database, including a UNC path if needed.")
    parser.add_argument("--target", help="Destination database (defaults to configured database_path).")
    args = parser.parse_args()
    source = Path(args.source).expanduser().resolve()
    target = Path(args.target).expanduser().resolve() if args.target else resolve_target()
    if not source.is_file():
        raise SystemExit(f"Source database not found: {source}")
    if source == target:
        raise SystemExit("Source and destination are the same file.")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".migration.tmp")
    previous = target.with_name(target.name + ".before-migration")
    if temporary.exists():
        temporary.unlink()
    try:
        with closing(sqlite3.connect(str(source), timeout=30)) as src:
            tables = {row[0] for row in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"campaigns", "versions"}.issubset(tables):
                raise SystemExit("Source database does not contain Campaign Manager campaigns and versions tables.")
            with closing(sqlite3.connect(str(temporary), timeout=30)) as dst:
                src.backup(dst)
        if target.exists():
            if previous.exists():
                raise SystemExit(f"Refusing to overwrite existing safety copy: {previous}")
            target.replace(previous)
        temporary.replace(target)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        if previous.exists() and not target.exists():
            previous.replace(target)
        raise
    with closing(sqlite3.connect(str(target))) as check:
        campaigns = check.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
    print(f"Migrated {campaigns} campaign(s) to: {target}")
    if previous.exists():
        print(f"Previous local database preserved at: {previous}")


if __name__ == "__main__":
    main()
