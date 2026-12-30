"""Validate an exported CPU control bundle using public inputs only. No GPU or model."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src/vajra"))
from protocol import CFG, HERE, check_controls, digest, fingerprint, need, read, rows
from research import TRAIN, screen_public


def inspect_bundle(folder):
    m, receipt = read(folder/"dev40.json"), read(folder/"smoke.json")
    check_controls(m, receipt)
    image = (folder/"image-id.txt").read_text().strip()
    need(re.fullmatch(r"sha256:[0-9a-f]{64}", image) and receipt["image"] == image,
         "Missing or mismatched immutable evaluator image ID")
    need(receipt["evaluator"] == digest(HERE/"dev.py") and receipt["packages"] == digest(folder/"packages.txt")
         and receipt["release_sha256"] == (folder/"release.sha256").read_text().strip(),
         "Worker artifacts differ from the control receipt")
    need(digest(TRAIN) == CFG["training_file_sha256"], "Unexpected training snapshot")
    return dict(image=image, manifest=fingerprint(m), overlap_flags=screen_public(rows(TRAIN), m),
                required="Review every public statement for leakage and argument ambiguity before replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(inspect_bundle(parser.parse_args().folder), indent=2))
