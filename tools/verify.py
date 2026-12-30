"""Local, CPU-light acceptance gate. No network, models, training or benchmark execution."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from restore import ROOT, verify

sys.path.insert(0, str(ROOT/"src/vajra"))
import audit
from protocol import CFG, need, read


def verify_history():
    with TemporaryDirectory(dir=ROOT/"docs/private") as tmp:
        copy = Path(tmp)/"before"
        verify(copy)
        kit = copy/"Indra-Vajra-10"
        for args in (["audit.py"], ["-m","unittest","-v","test_local"]):
            result = subprocess.run([sys.executable, "-B", *args], cwd=kit,
                                    capture_output=True, text=True, check=True)
            if args[0] == "audit.py":
                snapshot, _ = json.JSONDecoder().raw_decode(result.stdout)
                need(snapshot == read(audit.SNAPSHOT), "Restored kit and desktop snapshot differ")
            else:
                need("Ran 14 tests" in result.stderr, "Expected the original 14 tests")
        print("Restored kit: audit matched, 14 tests passed")
    need(audit.inspect() == read(audit.SNAPSHOT), "Migrated snapshot differs")
    print("Migrated audit: matched original, including log pairs and adapter SHA-256/CRC")


def verify_layout():
    notebooks = list((ROOT/"archive").rglob("*.ipynb"))
    for path in notebooks:
        for cell in read(path)["cells"]:
            if cell["cell_type"] == "code":
                compile("".join(cell["source"]), str(path), "exec")
    for folder in ("src","tests","tools"):
        for path in (ROOT/folder).rglob("*.py"):
            compile(path.read_bytes(), str(path), "exec")
    masks = read(ROOT/"reports/010/masks.json")
    need(masks["revision"] == CFG["revision"] and masks["encoding_sha256"] == CFG["encoding_sha256"]
         and masks["n"] == 126 and not masks["legacy_differences"], "Recorded mask preflight drift")
    entries = read(ROOT/"experiments/registry.json")["experiments"]
    ids = [x["id"] for x in entries]
    need(len(ids) == len(set(ids)) and {"009","010"} <= set(ids), "Experiment registry IDs")
    for row in entries:
        for location in row["evidence"]:
            need((ROOT/location).is_file(), "Missing registry evidence: " + location)
    for path in (ROOT/"README.md", ROOT/"GOAL.md", ROOT/"AGENTS.md", ROOT/"datasets/README.md",
                 ROOT/"checkpoints/README.md", *ROOT.glob("docs/*.md"),
                 *ROOT.glob("experiments/*/*.md"), *ROOT.glob("reports/*/*.md")):
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if not link.startswith(("https://","http://","#")):
                need((path.parent/link.split("#")[0]).exists(), f"Broken link {path.name}: {link}")
    print(f"Source and {len(notebooks)} notebooks compile; {len(ids)} registry entries and links checked")


if __name__ == "__main__":
    verify_history()
    verify_layout()
    suite = unittest.defaultTestLoader.discover(str(ROOT/"tests"))
    result = unittest.TextTestRunner(stream=sys.stdout).run(suite)
    if not result.wasSuccessful() or result.testsRun < 31:
        raise SystemExit(1)
    print("LOCAL PASS ONLY. No live EvalPlus controls, model scores, training or GPU work.")
