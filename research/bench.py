"""Score a checker. bench.py dev [--nli] [--errors]   (test is read only once the checker is frozen)"""
import collections, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import label
from groundcheck.checker import Checker

def predict(rows, nli=None):
    cache = {}
    t0 = time.perf_counter()
    for r in rows:
        if r["doc"] not in cache: cache[r["doc"]] = Checker((ROOT / f"data/docs/{r['doc']}.md").read_text(encoding="utf-8"), nli)
        v = cache[r["doc"]].check(r["claim"], r["question"]); r.update(pred=v.verdict, reason=v.reason, evidence=v.evidence, cover=v.score)
    return (time.perf_counter() - t0) / max(1, len(rows)) * 1000

def metrics(rows):
    tp = sum(r["label"] != "supported" and r["pred"] != "supported" for r in rows)
    fp = sum(r["label"] == "supported" and r["pred"] != "supported" for r in rows)
    fn = sum(r["label"] != "supported" and r["pred"] == "supported" for r in rows)
    tn = len(rows) - tp - fp - fn
    p, q = tp / max(1, tp + fp), tp / max(1, tp + fn)
    # A contradiction passed as supported is the costliest mistake, so it is tracked separately.
    con = [r for r in rows if r["label"] == "contradicted"]
    return dict(n=len(rows), precision=p, recall=q, f1=2 * p * q / max(1e-9, p + q), fpr=fp / max(1, fp + tn), fnr=fn / max(1, tp + fn),
                exact=sum(r["label"] == r["pred"] for r in rows) / max(1, len(rows)),
                contradictions_passed=f"{sum(r['pred'] == 'supported' for r in con)}/{len(con)}")

def line(name, rows):
    m = metrics(rows)
    print(f"{name:22} n={m['n']:<4} P {m['precision']:.2f} R {m['recall']:.2f} F1 {m['f1']:.2f} | FPR {m['fpr']:.2f} FNR {m['fnr']:.2f} | exact {m['exact']:.2f} | contradictions passed {m['contradictions_passed']}")


def errors_by_document(rows):
    """Show both costs of a change, with denominators for uneven document sizes."""
    print("document                  false alarms    missed problems")
    for doc in sorted({r["doc"] for r in rows}) + [None]:
        group = [r for r in rows if doc is None or r["doc"] == doc]
        correct = [r for r in group if r["label"] == "supported"]
        problems = [r for r in group if r["label"] != "supported"]
        alarms = sum(r["pred"] != "supported" for r in correct)
        misses = sum(r["pred"] == "supported" for r in problems)
        print(f"{doc or 'all natural':25} {alarms}/{len(correct):<12} {misses}/{len(problems)}")

if __name__ == "__main__":
    split = sys.argv[1]
    nat, con = label.load(split), label.controlled(split)
    nli = None
    if "--nli" in sys.argv:
        from groundcheck.semantic import Nli
        nli = Nli()
    ms = predict(nat + con, nli)
    line("natural", nat); line("controlled", con)
    if "--by-document" in sys.argv:
        errors_by_document(nat)
    print(f"{ms:.2f} ms per claim")
    for d in ("easy", "moderate", "hard", "challenging"): line("  " + d, [r for r in nat + con if r["difficulty"] == d])
    cats = collections.defaultdict(list)
    for r in con: cats[r["category"]].append(r["label"] == r["pred"] or (r["label"] != "supported" and r["pred"] != "supported"))
    print("  controlled, flagged correctly by category:", ", ".join(f"{k} {sum(v)}/{len(v)}" for k, v in sorted(cats.items())))
    if "--errors" in sys.argv:
        for r in nat + con:
            if (r["label"] == "supported") != (r["pred"] == "supported"):
                print(f"\n[{'FALSE ALARM' if r['label']=='supported' else 'MISSED'}] {r['id']} label={r['label']} pred={r['pred']} cover={r['cover']}\n  claim: {r['claim'][:260]}\n  why:   {r['reason'][:170]}\n  ref:   {r['evidence'][:200]}")
