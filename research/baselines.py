"""Reference points the checker has to beat, on the dev split."""
import collections, importlib.util, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "research"))
import label
from groundcheck.text import normalise, sentences

DOCS = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "data/docs").glob("*.md")}
def words(s): return set(re.findall(r"[a-z0-9]+", normalise(s).lower()))
SENTS = {d: [words(s) for s in sentences(t)] for d, t in DOCS.items()}

def always(c): return "supported"
def overlap(c):
    w = words(c["claim"]); best = max((len(w & s) / max(1, len(w)) for s in SENTS[c["doc"]]), default=0)
    return "supported" if best >= 0.5 else "unsupported"
def clawcal(path):
    s = importlib.util.spec_from_file_location("gatecore", path); g = importlib.util.module_from_spec(s); sys.modules["gatecore"] = g; s.loader.exec_module(g)
    def f(c):
        idx = {"d": dict(text=normalise(DOCS[c["doc"]]), doc_id="d", doc_title="", page_no=1, region=None)}
        return "unsupported" if g.evaluate([{"text": normalise(c["claim"]), "spans": ["d"]}], idx)[1]["stripped"] else "supported"
    return f

def score(rows, fn):
    tp = fp = fn_ = tn = 0
    for r in rows:
        bad, flag = r["label"] != "supported", fn(r) != "supported"
        tp += bad and flag; fp += (not bad) and flag; fn_ += bad and not flag; tn += (not bad) and not flag
    p, q = tp / max(1, tp + fp), tp / max(1, tp + fn_)
    return f"precision {p:.2f}  recall {q:.2f}  F1 {2*p*q/max(1e-9,p+q):.2f}  false alarms {fp}/{fp+tn}  missed {fn_}/{tp+fn_}"

if __name__ == "__main__":
    nat, con = label.load("dev"), label.controlled("dev")
    print("natural", len(nat), dict(collections.Counter(r["label"] for r in nat)), "| controlled", len(con))
    fns = {"always supported": always, "word overlap 0.5": overlap}
    if len(sys.argv) > 1: fns["ClawCal gate"] = clawcal(sys.argv[1])
    for n, f in fns.items(): print(f"{n:18} natural:    {score(nat, f)}\n{'':18} controlled: {score(con, f)}")
