"""Snapshot configured Windows data stores while AgentGuard is stopped."""

import argparse
import json
import sqlite3
import stat
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from uuid import UUID

from app.core.config import PROJECT_ROOT, checkpoint_path_for_database, get_settings
from app.core.database import Database
from app.core.sqlite_backup import create, digest, open_readonly, restore

BUNDLED_CHECKPOINT = "workflow.db"


def require_regular(path: Path) -> None:
    info = path.lstat()
    if (
        path.is_symlink()
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("Data bundle cannot include filesystem links")


def files(root: Path):
    require_regular(root)
    if not root.is_dir():
        raise ValueError("Expected a data directory")
    for path in sorted(root.iterdir()):
        require_regular(path)
        if path.is_dir():
            yield from files(path)
        elif path.is_file():
            yield path
        else:
            raise ValueError("Unsupported entry in data directory")


def copy_storage(source: Path, destination: Path) -> None:
    destination.mkdir()
    if source.exists() or source.is_symlink():
        for path in files(source):
            output = destination / path.relative_to(source)
            output.parent.mkdir(parents=True, exist_ok=True)
            copyfile(path, output)


def check_storage(root: Path, database: Path, checkpoint: Path) -> None:
    for store in (root / "chroma" / "chroma.sqlite3", checkpoint):
        if store.is_file():
            with closing(open_readonly(store)) as copy:
                if copy.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError(
                        "Additional SQLite store failed its integrity check"
                    )
    with closing(open_readonly(database)) as db:
        artifacts = db.execute(
            "SELECT project_id, report_id, format, digest FROM report_artifacts "
            "JOIN report_catalog ON report_catalog.id=report_artifacts.report_id"
        )
        for project, report, kind, checksum in artifacts:
            ext = {"json": "json", "markdown": "md", "html": "html"}[kind]
            path = (
                root
                / "reports"
                / str(int(project))
                / str(UUID(report))
                / f"report.{ext}"
            )
            if not path.is_file() or digest(path) != checksum:
                raise ValueError("Report artifact is missing or failed its checksum")


def snapshot(destination: Path) -> None:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("A new backup directory is required")
    settings = get_settings()
    db = Database(settings)
    checkpoint = settings.checkpoint_db_path
    try:
        with TemporaryDirectory(dir=destination.parent) as temporary:
            root = Path(temporary) / "bundle"
            root.mkdir()
            for source in (
                db.path,
                settings.agentguard_chroma_dir,
                settings.agentguard_report_output_dir,
                checkpoint,
            ):
                if source.exists() and destination.is_relative_to(source.resolve()):
                    raise ValueError(
                        "Backup directory must be outside the source stores"
                    )
            create(db.path, root / "business")
            copy_storage(settings.agentguard_chroma_dir, root / "chroma")
            copy_storage(settings.agentguard_report_output_dir, root / "reports")
            bundled_checkpoint = root / BUNDLED_CHECKPOINT
            if checkpoint.exists():
                require_regular(checkpoint)
                with (
                    closing(open_readonly(checkpoint)) as original,
                    closing(sqlite3.connect(bundled_checkpoint)) as copy,
                ):
                    original.backup(copy)
                    copy.execute("PRAGMA journal_mode=DELETE")
            check_storage(root, root / "business/database.sqlite", bundled_checkpoint)
            manifest = {
                "format": 1,
                "product_version": settings.app_version,
                "created_at": datetime.now(UTC).isoformat(),
                "files": {
                    p.relative_to(root).as_posix(): digest(p) for p in files(root)
                },
            }
            (root / "bundle.json").write_text(
                json.dumps(manifest, indent=2), encoding="utf-8"
            )
            root.rename(destination)
    finally:
        db.close_database()


def recover(bundle: Path, destination: Path) -> None:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("A new restore directory is required")
    require_regular(bundle)
    if destination.is_relative_to(bundle.resolve()):
        raise ValueError("Restore directory must be outside the backup")
    with TemporaryDirectory(dir=destination.parent) as temporary:
        root = Path(temporary) / "restored"
        copy_storage(bundle, root)
        manifest_path = root / "bundle.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        actual = {
            p.relative_to(root).as_posix(): digest(p)
            for p in files(root)
            if p != manifest_path
        }
        if manifest["format"] != 1 or manifest["files"] != actual:
            raise ValueError("Backup contents do not match their manifest")
        database = root / "agentguard.db"
        checkpoint = checkpoint_path_for_database(database)
        bundled_checkpoint = root / BUNDLED_CHECKPOINT
        if checkpoint.exists():
            raise ValueError("Restored checkpoint path already exists in the bundle")
        if bundled_checkpoint.is_file():
            bundled_checkpoint.rename(checkpoint)
        restore(root / "business", database)
        check_storage(root, database, checkpoint)
        root.rename(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("backup", "restore"))
    parser.add_argument("destination", type=Path)
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "backup":
            snapshot((PROJECT_ROOT / args.destination).resolve())
        elif args.bundle:
            recover(
                PROJECT_ROOT / args.bundle, (PROJECT_ROOT / args.destination).resolve()
            )
        else:
            parser.error("restore requires --bundle")
    except (ValueError, OSError, sqlite3.Error, KeyError, TypeError) as error:
        parser.exit(
            1, f"AgentGuard data operation failed ({type(error).__name__}): {error}\n"
        )


if __name__ == "__main__":
    main()
