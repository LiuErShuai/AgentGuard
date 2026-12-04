"""Create and restore local AgentGuard SQLite backups without overwriting files."""

import argparse
import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory

from app.core.config import PROJECT_ROOT


def open_readonly(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)


def validate(path: Path) -> list[str]:
    with closing(open_readonly(path)) as conn:
        if conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        if conn.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("SQLite backup contains unresolved foreign keys")
        versions = [
            row[0] for row in conn.execute("SELECT version_num FROM alembic_version")
        ]
        if not versions:
            raise ValueError("SQLite file has no migration revision")
        return sorted(versions)


def digest(path: Path) -> str:
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def create(source: Path, bundle: Path) -> None:
    if bundle.exists() or bundle.is_symlink():
        raise FileExistsError(bundle)
    with TemporaryDirectory(dir=bundle.parent) as workspace:
        staging = Path(workspace) / "bundle"
        staging.mkdir()
        database = staging / "database.sqlite"
        with (
            closing(open_readonly(source)) as original,
            closing(sqlite3.connect(database)) as copy,
        ):
            original.backup(copy)
            copy.execute("PRAGMA journal_mode=DELETE")
        metadata = {
            "format": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "revision": validate(database),
            "sha256": digest(database),
        }
        (staging / "manifest.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
        staging.rename(bundle)


def restore(bundle: Path, target: Path) -> None:
    with TemporaryDirectory(dir=target.parent) as workspace:
        database = Path(workspace) / "restored.sqlite"
        with (
            (bundle / "database.sqlite").open("rb") as source,
            database.open("xb") as staged,
        ):
            copyfileobj(source, staged)
        manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
        if manifest["format"] != 1 or digest(database) != manifest["sha256"]:
            raise ValueError("Backup checksum or format mismatch")
        if validate(database) != manifest["revision"]:
            raise ValueError("Backup revision mismatch")
        target.hardlink_to(database)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("create", "restore"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    action = create if args.operation == "create" else restore
    try:
        action(PROJECT_ROOT / args.source, PROJECT_ROOT / args.destination)
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"SQLite operation failed ({type(error).__name__}): {error}\n")


if __name__ == "__main__":
    main()
