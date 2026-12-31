"""Second labelling of a blind sample. `audit.py make` writes audit_sheet.csv; after filling in your_label, `audit.py score`."""
import csv, pathlib, random, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import label
PATH = ROOT / "data/audit_sheet.csv"
rows = label.load("test")
if sys.argv[1] == "make":
    if PATH.exists(): raise SystemExit("audit_sheet.csv already exists")
    rnd, pick = random.Random(11), []
    for lab, n in (("supported", 24), ("partial", 12), ("contradicted", 12), ("unsupported", 12)):
        pick += rnd.sample([r for r in rows if r["label"] == lab], n)
    rnd.shuffle(pick)
    with PATH.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["id", "document", "question", "claim", "your_label"])
        for r in pick: w.writerow([r["id"], f"data/docs/{r['doc']}.md", r["question"], r["claim"], ""])
    print("wrote", PATH, len(pick), "claims")
else:
    from sklearn.metrics import cohen_kappa_score
    truth = {r["id"]: r["label"] for r in rows}
    done = [r for r in csv.DictReader(PATH.open(encoding="utf-8-sig")) if r["your_label"].strip()]
    a, b = [r["your_label"].strip().lower() for r in done], [truth[r["id"]] for r in done]
    fa, fb = [x == "supported" for x in a], [x == "supported" for x in b]
    print(f"{len(done)} labelled. Same label: {sum(x == y for x, y in zip(a, b)) / len(a):.0%}, kappa {cohen_kappa_score(a, b):.2f}. "
          f"Same flag-or-not: {sum(x == y for x, y in zip(fa, fb)) / len(a):.0%}, kappa {cohen_kappa_score(fa, fb):.2f}")
    for r, y in zip(done, b):
        if r["your_label"].strip().lower() != y: print(f"  second: {r['your_label']}, dataset: {y} | {r['claim'][:140]}")
    # Do the benchmark results change when these labels replace the originals?
    import json
    import bench
    pred = json.loads((ROOT / "results/predictions.test.json").read_text(encoding="utf-8"))["claims"]
    methods = {"rules": {i: p["rules"] for i, p in pred.items()}, "rules + NLI": {i: p["hybrid"] for i, p in pred.items()}}
    for j in ("gpt", "gemini"):
        methods[f"{j} judge alone"] = {i: "supported" if v == "skip" else v for f in (ROOT / "results/judge").glob(f"{j}.alone.test.*.json")
                                       for i, v in json.loads(f.read_text(encoding="utf-8"))["labels"].items()}
    second = dict(zip((r["id"] for r in done), a))
    print("\nF1 on all test sentences: original labels -> second labels swapped in")
    for name, p in methods.items():
        f1 = [bench.metrics([dict(r, pred=p[r["id"]], label=s.get(r["id"], r["label"])) for r in rows])["f1"] for s in ({}, second)]
        print(f"  {name:18} {f1[0]:.3f} -> {f1[1]:.3f}")
