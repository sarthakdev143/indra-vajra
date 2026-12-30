"""Verify the 2026-12-30 inventory or reconstruct it in a NEW private directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "reports/migration.json"
MANIFEST_SHA = "a8aebf409be19f346117f9146a9c35c85d5c1bda088de8baab4cb5d9c859a6f5"


def check(path, row):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    if path.stat().st_size != row["bytes"] or h.hexdigest() != row["sha256"]:
        raise ValueError(f"Inventory mismatch: {row['original']}")


def verify(destination=None):
    payload = MANIFEST.read_bytes()
    if sha256(payload).hexdigest() != MANIFEST_SHA:
        raise ValueError("Migration manifest changed. Inspect before restoring.")
    rows = json.loads(payload)["files"]
    for row in rows:
        source = ROOT / row["stored"]
        if not source.resolve().is_relative_to(ROOT) or source.is_symlink():
            raise ValueError("Relocated source is unsafe")
        check(source, row)
    if destination is not None:
        destination.mkdir(mode=0o700, exist_ok=False)
        for row in rows:
            out = destination / row["original"]
            out.parent.mkdir(parents=True, exist_ok=True)
            with (ROOT / row["stored"]).open("rb") as src, out.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            check(out, row)
    print(f"{len(rows)} original files verified" + (" and reconstructed" if destination else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--to", type=Path, help="New, private folder; includes private access notes.")
    verify(parser.parse_args().to)
