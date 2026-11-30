import json
import sys
from pathlib import Path

OUTPUT_BYTES = 2_097_152


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from app.analyzer.analysis import analyze_file_versions
    from app.analyzer.types import Limits, limit_exceeded

    request = json.load(sys.stdin.buffer)
    limits = Limits(**request.pop("limits"))
    result = analyze_file_versions(**request, limits=limits)
    payload = json.dumps(result, ensure_ascii=True, separators=(",", ":")).encode(
        "ascii"
    )
    if len(payload) > OUTPUT_BYTES:
        payload = json.dumps({"error": limit_exceeded().diagnostic()}).encode("ascii")
    sys.stdout.buffer.write(payload)


if __name__ == "__main__":
    main()
