import json
import sys
from pathlib import Path

from tests.git_fixture import git
from tests.structure_fixture import snapshot

SOURCES = {
    "utils.py": "def calculate_total(price):\n    return price * 1.1\n",
    "repository.py": (
        "from utils import calculate_total\n\n"
        "def save_order(price):\n    return calculate_total(price)\n"
    ),
    "service.py": (
        "from repository import save_order\n\n"
        "def create_order(price):\n    return save_order(price)\n"
    ),
    "controller.py": (
        "from service import create_order\n"
        "if FLAG:\n    from utils import calculate_total as trial\n\n"
        "def handle_request(price):\n    return create_order(price)\n\n"
        "def experimental(price, service):\n    trial(price)\n"
        "    service.create_order(price)\n    return getattr(service, 'save')()\n"
    ),
    "module_a.py": (
        "from module_b import process_b\ndef process_a(): return process_b()\n"
    ),
    "module_b.py": (
        "from module_a import process_a\ndef process_b(): return process_a()\n"
    ),
}


def build(root: Path) -> dict:
    root.mkdir()
    git(root, "init", "--template=", "-b", "main")
    sources = {
        **SOURCES,
        "sentinel.py": (
            f"from pathlib import Path\nPath({str(root / 'EXECUTED')!r}).touch()\n"
        ),
    }
    for path, source in sources.items():
        (root / path).write_bytes(source.encode())
    git(root, "add", "--all")
    git(root, "commit", "-m", "dependency baseline")
    base = git(root, "rev-parse", "HEAD")
    (root / "utils.py").write_bytes(SOURCES["utils.py"].replace("1.1", "1.2").encode())
    git(root, "add", "utils.py")
    git(root, "commit", "-m", "change total")
    target = git(root, "rev-parse", "HEAD")
    (root / "utils.py").write_bytes(b"def uncommitted(): pass\n")
    return {
        "root": str(root),
        "base": base,
        "target": target,
        "snapshot": snapshot(root),
    }


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    print(json.dumps(snapshot(path) if len(sys.argv) > 2 else build(path)))
