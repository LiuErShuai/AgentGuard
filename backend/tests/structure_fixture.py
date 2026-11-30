import hashlib
import json
import sys
from pathlib import Path

from tests.git_fixture import git

NAME = "订单 服务.py"
BASE = """from utils import validate

class OrderService:
    def create_order(self, data):
        validate(data)
        return data
"""
TARGET = """from utils import validate, calculate_total

class OrderService:
    def create_order(self, data, user_id: int):
        validate(data)
        total = calculate_total(data)
        return {"user_id": user_id, "total": total}

    def cancel_order(self, order_id):
        return order_id
"""


def snapshot(root: Path) -> dict:
    files = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.iterdir()
        if path.is_file()
    }
    return dict(
        head=git(root, "rev-parse", "HEAD"),
        files=files,
        index=hashlib.sha256((root / ".git" / "index").read_bytes()).hexdigest(),
        status=git(root, "--no-optional-locks", "status", "--porcelain"),
    )


def build(root: Path) -> dict:
    root.mkdir()
    git(root, "init", "--template=", "-b", "main")
    marker = root / "EXECUTED"
    sentinel = f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
    (root / NAME).write_bytes((BASE + sentinel).encode("utf-8"))
    (root / "broken.py").write_bytes(b"def before():\n    pass\n")
    (root / "gone.py").write_bytes(b"def gone():\n    pass\n")
    (root / "old name.pyi").write_bytes(b"\xef\xbb\xbfdef typed() -> str: ...\r\n")
    (root / "readme.txt").write_bytes(b"before\n")
    git(root, "add", "--all")
    git(root, "commit", "-m", "base structure")
    base = git(root, "rev-parse", "HEAD")
    (root / NAME).write_bytes((TARGET + sentinel).encode("utf-8"))
    (root / "broken.py").write_bytes(b"def broken(:\n")
    (root / "gone.py").unlink()
    (root / "old name.pyi").rename(root / "新 名.pyi")
    (root / "latin.py").write_bytes(b"# coding: latin-1\nname = 'caf\xe9'\n")
    (root / "data.py").write_bytes(b"\0binary\n")
    (root / "readme.txt").write_bytes(b"after\n")
    git(root, "add", "--all")
    git(root, "commit", "-m", "target structure")
    target = git(root, "rev-parse", "HEAD")
    (root / NAME).write_bytes(b"def uncommitted(): pass\n")
    return {
        "root": str(root),
        "base": base,
        "target": target,
        "name": NAME,
        "snapshot": snapshot(root),
    }


if __name__ == "__main__":
    root_path = Path(sys.argv[1]).resolve()
    print(json.dumps(snapshot(root_path) if len(sys.argv) > 2 else build(root_path)))
