"""Score every configuration on the held-out test split and write results/test_metrics.json.

Confidence intervals resample whole documents, because sentences from one document are not independent.
"""
import collections, hashlib, json, pathlib, random, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import bench, label
from baselines import overlap

frozen = json.loads((ROOT / "results/frozen.json").read_text(encoding="utf-8"))
for f, h in frozen["sha256"].items():
    if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h: print(f"note: {f} has changed since the freeze")
P = json.loads((ROOT / "results/predictions.test.json").read_text(encoding="utf-8")); pred = P["claims"]
nat, con = label.load("test"), label.controlled("test")

configs = {"word overlap (baseline)": lambda r: overlap(r), "rules": lambda r: pred[r["id"]]["rules"],
           "NLI only": lambda r: pred[r["id"]]["nli"], "rules + NLI": lambda r: pred[r["id"]]["hybrid"]}
secs = {}
for judge in ("gpt", "gemini"):
    for mode, name in (("alone", "alone"), ("rules", "+ rules"), ("nli", "+ NLI"), ("hybrid", "+ rules + NLI")):
        files = list((ROOT / "results/judge").glob(f"{judge}.{mode}.test.*.json")); got = {}; s = 0
        for f in files: d = json.loads(f.read_text(encoding="utf-8")); got |= d["labels"]; s += d["seconds"]
        if len(files) == 11:
            n = f"{judge} judge {name}"; secs[n] = s / len(got) * 1000
            # A judge's "skip" means it saw nothing to flag.
            configs[n] = lambda r, g=got: "supported" if g[r["id"]] == "skip" else g[r["id"]]

def ci(rows):
    docs = collections.defaultdict(list); [docs[r["doc"]].append(r) for r in rows]; keys, rnd = sorted(docs), random.Random(0)
    f = sorted(bench.metrics([r for k in rnd.choices(keys, k=len(keys)) for r in docs[k]])["f1"] for _ in range(1000))
    return f[25], f[974]

out = {}
print(f"{len(nat)} held-out sentences, {sum(r['label'] != 'supported' for r in nat)} with a problem\n")
print(f"{'':26} prec  rec   F1    95% CI        FPR   FNR   exact contradictions passed")
for name, fn in configs.items():
    rows = [dict(r, pred=fn(r)) for r in nat]; m = bench.metrics(rows); lo, hi = ci(rows)
    print(f"{name:26} {m['precision']:.2f}  {m['recall']:.2f}  {m['f1']:.2f}  [{lo:.2f}, {hi:.2f}]  {m['fpr']:.2f}  {m['fnr']:.2f}  {m['exact']:.2f}  {m['contradictions_passed']}")
    entry = dict(m, ci=[lo, hi], ms_per_claim=round(secs.get(name, {"rules": P["ms_rules"], "NLI only": P["ms_nli"]}.get(name, 0)), 2))
    entry["by_difficulty"] = {d: round(bench.metrics([r for r in rows if r["difficulty"] == d])["f1"], 3) for d in ("easy", "moderate", "hard", "challenging")}
    entry["recall_by_label"] = {l: f"{sum(r['pred'] != 'supported' for r in rows if r['label'] == l)}/{sum(r['label'] == l for r in rows)}" for l in ("partial", "contradicted", "unsupported")}
    entry["by_answer_model"] = {k: round(bench.metrics([r for r in rows if r["model"] == k])["f1"], 3) for k in sorted({r["model"] for r in rows})}
    out[name] = entry
    if name in ("rules", "rules + NLI", "NLI only"):
        out[name]["controlled"] = bench.metrics([dict(r, pred=fn(r)) for r in con])
print("\nF1 by difficulty (easy, moderate, hard, challenging) and catch rate by label")
for n, e in out.items(): print(f"{n:26}", *(f"{v:.2f}" for v in e["by_difficulty"].values()), " ", e["recall_by_label"])
print("\nF1 by the model that wrote the answers"); [print(f"{n:26}", e["by_answer_model"]) for n, e in out.items()]
print("\ncontrolled test claims:", {n: round(e["controlled"]["f1"], 2) for n, e in out.items() if "controlled" in e})

def paired(a, b):
    """F1 of a minus F1 of b, resampling documents: the difference and its 95% interval."""
    A, B = [dict(r, pred=configs[a](r)) for r in nat], [dict(r, pred=configs[b](r)) for r in nat]
    ix = collections.defaultdict(list); [ix[r["doc"]].append(i) for i, r in enumerate(nat)]; keys, rnd, d = sorted(ix), random.Random(1), []
    for _ in range(1000):
        s = [i for k in rnd.choices(keys, k=len(keys)) for i in ix[k]]
        d.append(bench.metrics([A[i] for i in s])["f1"] - bench.metrics([B[i] for i in s])["f1"])
    d.sort(); return bench.metrics(A)["f1"] - bench.metrics(B)["f1"], d[25], d[974]

print("\npaired differences in F1 (interval excluding 0 means the gap is unlikely to be chance)")
out["paired"] = {}
pairs = [("rules", "word overlap (baseline)"), ("rules + NLI", "word overlap (baseline)"), ("rules + NLI", "rules"), ("gpt judge alone", "rules + NLI"),
         *((f"{j} judge {m}", f"{j} judge alone") for j in ("gpt", "gemini") for m in ("+ rules", "+ NLI", "+ rules + NLI"))]
for a, b in pairs:
    if a in configs and b in configs:
        d, lo, hi = paired(a, b); out["paired"][f"{a} vs {b}"] = [round(x, 3) for x in (d, lo, hi)]
        print(f"  {a:26} vs {b:26} {d:+.3f}  [{lo:+.3f}, {hi:+.3f}]")
(ROOT / "results/test_metrics.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
