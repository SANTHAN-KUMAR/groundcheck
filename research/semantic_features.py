"""Compute and cache semantic scores for every labelled claim, so threshold work needs no model runs.

For a claim: embed it, take the five closest reference passages (a passage is a sentence with its
heading and its two neighbours), then score each passage with NLI. usage: semantic_features.py dev nli-base
"""
import hashlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import numpy as np
import label
from groundcheck.semantic import Embedder, Nli
from groundcheck.text import units

def passages(doc):
    u = units(doc); out = []
    for i, (s, c) in enumerate(u):
        near = " ".join(x for x, cc in u[max(0, i - 1): i + 2] if cc == c)
        out.append((f"{c}: {s}" if c else s, f"{c}: {near}" if c else near))
    return out

if __name__ == "__main__":
    split, model = sys.argv[1:3]
    path = ROOT / f"results/semantic.{model}.{split}.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    rows = label.load(split) + label.controlled(split)
    key = lambda r: hashlib.sha1((r["doc"] + "\0" + r["claim"]).encode()).hexdigest()[:16]
    todo = {key(r): r for r in rows if key(r) not in cache}
    emb, nli, t0 = Embedder(), Nli(model), time.perf_counter()
    for doc in sorted({r["doc"] for r in todo.values()}):
        ps = passages((ROOT / f"data/docs/{doc}.md").read_text(encoding="utf-8")); pv = emb([a for a, _ in ps])
        ks = [k for k, r in todo.items() if r["doc"] == doc]; sims = emb([todo[k]["claim"] for k in ks]) @ pv.T
        pairs, where = [], []
        for k, s in zip(ks, sims):
            top = np.argsort(-s)[:5]; cache[k] = {"sim": round(float(s.max()), 4), "nli": []}
            for i in top:
                for width in (0, 1): pairs.append((ps[i][width], todo[k]["claim"])); where.append((k, int(i), width, float(s[i])))
        for (k, i, w, s), p in zip(where, nli(pairs)): cache[k]["nli"].append([i, w, round(s, 3), *(round(x, 4) for x in p)])
    path.write_text(json.dumps(cache), encoding="utf-8")
    print(f"{model} {split}: {len(todo)} new claims, {(time.perf_counter() - t0) / max(1, len(todo)) * 1000:.0f} ms per claim")
