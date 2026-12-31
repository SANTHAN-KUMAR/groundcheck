"""A second test on six new documents, with answers from two local models that nobody had read.

  fresh.py generate <model>   ask the questions      fresh.py predict   save verdicts (refuses if labels exist)
  fresh.py score              compare with labels
"""
import hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
from groundcheck.checker import Checker
from groundcheck.text import sentences
DATA, OUT = ROOT / "data/fresh", ROOT / "results/fresh"
LABELS, PRED = DATA / "labels.txt", OUT / "predictions.json"

def claims():
    for path in sorted(OUT.glob("*.jsonl")):
        for r in sorted(map(json.loads, path.open(encoding="utf-8")), key=lambda r: r["id"]):
            for i, s in enumerate(sentences(r["answer"])):
                yield dict(id=f"{path.stem}:{r['doc']}/{r['id'].split('/')[1]}/{i}", doc=r["doc"], question=r["question"], claim=s, model=path.stem)

def predict():
    from baselines import words
    from groundcheck.semantic import Nli
    assert not LABELS.exists(), "labels already exist"
    text = {p.stem: p.read_text(encoding="utf-8") for p in (DATA / "docs").glob("*.md")}
    plain, nli, out = {d: Checker(t) for d, t in text.items()}, Nli(), {}
    model = {d: Checker(t, nli) for d, t in text.items()}; bags = {d: [words(s) for s in sentences(t)] for d, t in text.items()}
    for r in claims():
        w = words(r["claim"]); best = max(len(w & b) / max(1, len(w)) for b in bags[r["doc"]])
        out[r["id"]] = dict(overlap="supported" if best >= 0.5 else "unsupported", rules=plain[r["doc"]].check(r["claim"], r["question"]).verdict,
                            hybrid=model[r["doc"]].check(r["claim"], r["question"]).verdict)
    sha = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in ("groundcheck/checker.py", "groundcheck/text.py")}
    PRED.write_text(json.dumps(dict(sha256=sha, claims=out), indent=1) + "\n", encoding="utf-8", newline="\n"); print(len(out), "claims predicted")

def score():
    import bench
    from label import LABELS as names
    ex = {}
    for l in LABELS.read_text(encoding="utf-8").splitlines():
        if l.strip() and not l.startswith("#"):
            k, lab = l.split()[:2]; assert lab in names and k not in ex, l; ex[k] = lab
    saved = json.loads(PRED.read_text(encoding="utf-8")); rows = [dict(r, label=ex.pop(r["id"], "supported")) for r in claims()]
    assert not ex, f"unknown sentences: {list(ex)}"
    rows = [r for r in rows if r["label"] != "skip"]
    for name, key in (("shared words", "overlap"), ("rules", "rules"), ("rules + NLI", "hybrid")):
        bench.line(name, [dict(r, pred=saved["claims"][r["id"]][key]) for r in rows])
    return rows, saved["claims"]

if __name__ == "__main__":
    if sys.argv[1] == "generate":
        import generate
        OUT.mkdir(parents=True, exist_ok=True); generate.OUT, generate.QUESTIONS, generate.DOCS = OUT, DATA / "questions.json", DATA / "docs"
        generate.main("local", sys.argv[2])
    else: {"predict": predict, "score": score}[sys.argv[1]]()
