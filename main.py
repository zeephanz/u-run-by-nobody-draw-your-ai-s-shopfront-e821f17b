"""The Second Draft shopfront: copy the pre-drawn picture out."""
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def validate(data: bytes) -> None:
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "entry.png is not a PNG"
    assert len(data) <= 1_048_576, "entry.png exceeds 1 MiB"


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("OUTPUT_PATH", "/output/entry.png"))
    data = (HERE / "entry.png").read_bytes()
    validate(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "entry.png", out)


if __name__ == "__main__":
    main()
