import json
import sys
from hashlib import sha256
from pathlib import Path

from tests.git_fixture import git

ORDER = """class OrderService:

    def create_order(self, user_id, amount):
        return {
            "user_id": user_id,
            "amount": amount
        }
"""
ORDER_PATH = "app/services/order.py"


def snapshot(root: Path) -> dict:
    files = {
        path.relative_to(root).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }
    return {
        "files": files,
        "head": git(root, "rev-parse", "HEAD"),
        "index": sha256((root / ".git" / "index").read_bytes()).hexdigest(),
        "status": git(root, "--no-optional-locks", "status", "--porcelain"),
    }


def build(root: Path) -> dict:
    root.mkdir()
    git(root, "init", "--template=", "-b", "main")
    fixture = {
        ORDER_PATH: ORDER,
        "app/models/user.py": "class User:\n    id: int\n",
        "README.md": (
            "# Demo Project\n\nOrder management.\n\n"
            "## Architecture\nOrderService handles order creation.\n"
        ),
        "docs/architecture.md": (
            "# Architecture\n## 订单服务\nOrderService implements create_order.\n"
        ),
        "docs/retired.txt": "Obsolete catalog instructions for the old release.\n",
        "docs/unsafe.md": 'api_key = "DEMO_POLICY_TEST_VALUE"\n',
        "verify_static.py": (
            f"from pathlib import Path\nPath({str(root / 'EXECUTED')!r}).touch()\n"
        ),
    }
    for name, content in fixture.items():
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content.encode())
    git(root, "add", "--all")
    git(root, "commit", "-m", "knowledge baseline")
    base = git(root, "rev-parse", "HEAD")
    (root / ORDER_PATH).write_bytes(
        ORDER.replace('"amount": amount', '"amount": amount * 2').encode()
    )
    (root / "docs/retired.txt").unlink()
    git(root, "add", "--all")
    git(root, "commit", "-m", "knowledge update")
    target = git(root, "rev-parse", "HEAD")
    (root / ORDER_PATH).write_bytes(b"def uncommitted(): pass\n")
    return {
        "root": str(root),
        "base": base,
        "target": target,
        "snapshot": snapshot(root),
    }


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    print(json.dumps(snapshot(path) if len(sys.argv) > 2 else build(path)))
