import json
import os
import subprocess
import sys
from pathlib import Path


def git(
    root: Path, *args: str, data: bytes | None = None, date: str | None = None
) -> str:
    env = os.environ.copy()
    if date:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    command = [
        "git",
        "-C",
        str(root),
        "-c",
        "user.name=Test Author",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "-c",
        f"core.hooksPath={root / 'missing-hooks'}",
        *args,
    ]
    return (
        subprocess.run(
            command,
            input=data,
            env=env,
            capture_output=True,
            check=True,
            timeout=12,
        )
        .stdout.decode("utf-8")
        .strip()
    )


def build(root: Path) -> dict[str, str]:
    root.mkdir()
    git(root, "init", "--template=", "-b", "main")
    files = {
        "old name.txt": "Identical rename content, no semantic change.\n",
        "remove.txt": "removed only from target\n",
        "seed.txt": "portable unique copy source\n" * 12,
        "routine.py": "".join(f"line_{i} = {i}\n" for i in range(1, 41)),
        "mode.sh": "printf mode\n",
        "kind.txt": "regular file content\n",
    }
    for name, value in files.items():
        (root / name).write_bytes(value.encode("utf-8"))
    (root / "asset.bin").write_bytes(b"\0\x01\xfe")
    git(root, "add", "--all")
    git(
        root,
        "commit",
        "-m",
        "初始提交",
        "-m",
        "保留第二段。",
        date="2025-01-01T09:00:00+08:00",
    )
    base = git(root, "rev-parse", "HEAD")
    (root / "old name.txt").rename(root / "中文 文件.txt")
    (root / "remove.txt").unlink()
    (root / "seed-copy.txt").write_bytes((root / "seed.txt").read_bytes())
    (root / "new.py").write_bytes(b"new_value = True\n")
    (root / "asset.bin").write_bytes(b"\0\x99\x98")
    original = files["routine.py"]
    updated = original.replace(
        "line_2 = 2\n", 'line_2 = "<img src=x onerror=alert(1)>"\n'
    )
    updated = updated.replace("line_39 = 39\n", "line_39 = 390\n")
    (root / "routine.py").write_bytes(updated.encode())
    git(root, "add", "--all")
    git(root, "update-index", "--chmod=+x", "mode.sh")
    blob = git(root, "hash-object", "-w", "--stdin", data=b"new.py")
    git(root, "update-index", "--cacheinfo", f"120000,{blob},kind.txt")
    git(root, "update-index", "--add", "--cacheinfo", f"160000,{base},vendor")
    git(
        root,
        "commit",
        "-m",
        "更新 Python 文件与资源",
        "-m",
        "包含多处差异。",
        date="2025-02-01T09:00:00+08:00",
    )
    target = git(root, "rev-parse", "HEAD")
    side = git(
        root,
        "commit-tree",
        f"{base}^{{tree}}",
        "-p",
        base,
        "-m",
        "side",
        date="2025-01-15T01:00:00Z",
    )
    merge = git(
        root,
        "commit-tree",
        f"{target}^{{tree}}",
        "-p",
        target,
        "-p",
        side,
        "-m",
        "merge",
        date="2025-03-01T01:00:00Z",
    )
    git(root, "update-ref", "refs/heads/side", side)
    git(root, "update-ref", "refs/heads/merged", merge)
    git(root, "update-ref", "refs/remotes/origin/main", base)
    return {
        "root": str(root),
        "base": base,
        "target": target,
        "side": side,
        "merge": merge,
    }


if __name__ == "__main__":
    print(json.dumps(build(Path(sys.argv[1]).resolve())))
