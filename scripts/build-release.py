"""Build an allowlisted Windows source release."""

import argparse
import json
import os
import re
import tomllib
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
TREES = {
    "backend/app": {".py"},
    "backend/alembic": {".py", ".mako"},
    "backend/tests": {".py"},
    "frontend/src": {".vue", ".js", ".css", ".svg", ".png"},
    "frontend/public": {".svg", ".png", ".ico"},
    "frontend/tests": {".js", ".mjs"},
    "docs": {".md"},
    "scripts": {".ps1", ".py", ".bat", ".mjs"},
}
FILES = (
    "README.md",
    "AGENTS.md",
    ".gitignore",
    "VERSION",
    "backend/alembic.ini",
    "backend/pyproject.toml",
    "backend/requirements.txt",
    "backend/requirements-windows-py311.lock",
    "backend/main.py",
    "frontend/index.html",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/vite.config.js",
    "frontend/local-config.js",
    "frontend/local-runner.mjs",
)
SENSITIVE = re.compile(
    rb"\b(?:sk-(?:proj-)?[A-Za-z0-9]{26,}|gh[pousr]_[A-Za-z0-9]{25,})\b"
)


def build(output: Path) -> tuple[Path, Path]:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    package = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text(encoding="utf-8"))
    backend = tomllib.loads(
        (ROOT / "backend/pyproject.toml").read_text(encoding="utf-8")
    )
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or {
        package["version"],
        lock["version"],
        lock["packages"][""]["version"],
        backend["project"]["version"],
    } != {version}:
        raise ValueError("Version mismatch")
    manifest = {ROOT / name for name in FILES}
    for folder, allowed in TREES.items():
        manifest.update(
            path
            for path in (ROOT / folder).rglob("*")
            if path.suffix in allowed and path.is_file()
        )
    license_path = ROOT / "LICENSE"
    if license_path.is_file():
        manifest.add(license_path)
    output.mkdir(parents=True, exist_ok=True)
    prefix = f"AgentGuard-v{version}"
    archive = output / f"{prefix}-windows-x64.zip"
    checksum = archive.with_suffix(".zip.sha256")
    if archive.exists() or checksum.exists():
        raise FileExistsError("Choose a new release output directory")
    configured_secrets = [
        os.environ[key].encode()
        for key in (
            "DEEPSEEK_API_KEY",
            "OPENAI_API_KEY",
            "AGENTGUARD_LLM_API_KEY",
            "AGENTGUARD_EMBEDDING_API_KEY",
            "EMBEDDING_API_KEY",
        )
        if len(os.environ.get(key, "").strip()) >= 8
    ]
    with TemporaryDirectory(dir=output) as temporary:
        staged = Path(temporary) / archive.name
        with ZipFile(staged, "x", compression=ZIP_DEFLATED, compresslevel=9) as zipped:
            for path in sorted(manifest):
                relative = path.relative_to(ROOT)
                if path.resolve() != path or path.is_symlink():
                    raise ValueError(
                        f"Release input resolves outside its source path: {relative}"
                    )
                data = path.read_bytes()
                if (
                    SENSITIVE.search(data)
                    or (b"-----BEGIN " + b"PRIVATE KEY-----") in data
                    or any(secret in data for secret in configured_secrets)
                ):
                    raise ValueError(f"Possible credential in {relative}")
                zipped.writestr(f"{prefix}/{relative.as_posix()}", data)
        with ZipFile(staged) as zipped:
            if zipped.testzip() is not None:
                raise ValueError("ZIP CRC validation failed")
        with staged.open("rb") as content:
            sha = file_digest(content, "sha256").hexdigest()
        archive.hardlink_to(staged)
        with checksum.open("x", encoding="ascii") as handle:
            handle.write(f"{sha}  {archive.name}\n")
    return archive, checksum


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "release")
    args = parser.parse_args()
    for artifact in build(args.output.resolve()):
        print(artifact)
