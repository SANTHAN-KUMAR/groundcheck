"""Check that the current rules give exactly the verdicts saved at the freeze, for every test claim."""
import argparse, json, pathlib, sys
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--compare", action="store_true", help="report differences without requiring identical verdicts")
args = parser.parse_args()
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import judge, label
from groundcheck.checker import Checker
saved = json.loads((ROOT / "results/predictions.test.json").read_text(encoding="utf-8"))["claims"]
rows = [r for g in judge.claims("test").values() for r in g] + label.controlled("test")
ck = {d: Checker((ROOT / f"data/docs/{d}.md").read_text(encoding="utf-8")) for d in {r["doc"] for r in rows}}
diff = [r["id"] for r in rows if ck[r["doc"]]._rules(r["claim"], r["question"]).verdict != saved[r["id"]]["rules"]]
print(f"{len(rows)} claims, {len(diff)} verdicts differ from the freeze")
if diff and not args.compare:
    sys.exit(1)
