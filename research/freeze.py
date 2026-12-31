"""Freeze the checker, then predict every sampled test claim before any test label exists."""
import hashlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import judge
from groundcheck.checker import Checker
from groundcheck.semantic import Nli
assert not list((ROOT / "data/labels").glob("*.test.txt")), "test labels already exist"
files = ["groundcheck/checker.py", "groundcheck/text.py", "groundcheck/semantic.py", "data/labels/sample.json", "data/controlled.psv", "research/models.json"]
frozen = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S"), "settings": {k: getattr(Checker, k) for k in ("SUPPORT", "RELATED", "NEGATION", "CLEAR")},
          "nli_only_threshold": 0.5, "sha256": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in files}}
(ROOT / "results/frozen.json").write_text(json.dumps(frozen, indent=1) + "\n", encoding="utf-8")
nli, out, tr, ts, n = Nli(), {}, 0.0, 0.0, 0
import label
groups = judge.claims("test")
for r in label.controlled("test"): groups.setdefault(r["doc"], []).append(r)
for doc, rows in groups.items():
    ck = Checker((ROOT / f"data/docs/{doc}.md").read_text(encoding="utf-8"), nli)
    for r in rows:
        t = time.perf_counter(); v = ck._rules(r["claim"], r["question"]); tr += time.perf_counter() - t
        t = time.perf_counter(); e, i = ck._entailment(r["claim"], r["question"]); ts += time.perf_counter() - t; n += 1
        hybrid = "supported" if v.verdict != "supported" and not v.hard and e >= ck.CLEAR else v.verdict
        out[r["id"]] = dict(rules=v.verdict, reason=v.reason, evidence=v.evidence, entail=round(e, 4), nli="supported" if e >= 0.5 else "unsupported", hybrid=hybrid)
(ROOT / "results/predictions.test.json").write_text(json.dumps(dict(ms_rules=round(tr / n * 1000, 2), ms_nli=round(ts / n * 1000, 1), claims=out), ensure_ascii=False, indent=1), encoding="utf-8")
print(n, "claims; rules", round(tr / n * 1000, 2), "ms, NLI", round(ts / n * 1000), "ms per claim")
