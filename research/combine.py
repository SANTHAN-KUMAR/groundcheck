"""Compare rules, semantic models and both together. Dev only, scored on documents not used for fitting.

Each configuration is a small logistic regression. Predictions for a document come from a model fitted
on the other documents, so no document helps to score itself.
"""
import hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import bench, label

key = lambda r: hashlib.sha1((r["doc"] + "\0" + r["claim"]).encode()).hexdigest()[:16]

def nli_features(f):
    n = f["nli"]; ent = [x[3] for x in n]; con = [x[4] for x in n]
    best = max(n, key=lambda x: x[3] + x[4])              # the passage with the clearest opinion
    return [max(ent), max(con), ent[0], con[0], best[3] - best[4]]

def rule_features(r):
    return [r["cover"], *(float(r["pred"] == v) for v in ("supported", "partial", "contradicted", "unsupported"))]

def report(name, rows, p, thr=0.5):
    from sklearn.metrics import roc_auc_score
    auc = roc_auc_score([r["label"] != "supported" for r in rows], p)
    for r, x in zip(rows, p): r["pred"] = "flag" if x >= thr else "supported"
    m = bench.metrics(rows)
    print(f"{name:34} P {m['precision']:.2f} R {m['recall']:.2f} F1 {m['f1']:.2f} | FPR {m['fpr']:.2f} FNR {m['fnr']:.2f} | contradictions passed {m['contradictions_passed']} | AUC {auc:.3f}")
    return m["f1"]

if __name__ == "__main__":
    rows = label.load("dev"); bench.predict(rows)
    y = np.array([r["label"] != "supported" for r in rows]); g = np.array([r["doc"] for r in rows])
    rules = np.array([rule_features(r) for r in rows]); print(len(rows), "sentences,", y.sum(), "with a problem")
    m = bench.metrics(rows); print(f"{'rules, hand-set thresholds':34} P {m['precision']:.2f} R {m['recall']:.2f} F1 {m['f1']:.2f} | FPR {m['fpr']:.2f} FNR {m['fnr']:.2f} | contradictions passed {m['contradictions_passed']}")
    def cv(X):
        return cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(alpha=1 / 0.3, class_weight="balanced")), X, y, groups=g, cv=GroupKFold(11), method="predict_proba")[:, 1]
    report("rules, fitted", rows, cv(rules))
    for model in ("nli-xsmall", "nli-base"):
        path = ROOT / f"results/semantic.{model}.dev.json"
        if not path.exists(): continue
        c = json.loads(path.read_text(encoding="utf-8"))
        if any(key(r) not in c for r in rows): print(model, "scores incomplete"); continue
        F = [c[key(r)] for r in rows]; sem = np.array([nli_features(f) for f in F]); sim = np.array([[f["sim"]] for f in F])
        if model == "nli-xsmall": report("embedding similarity only", rows, cv(sim))
        report(f"{model}: max entailment < 0.5", rows, 1 - sem[:, 0])
        report(f"{model} only, fitted", rows, cv(sem))
        report(f"{model} + rules", rows, cv(np.hstack([rules, sem])))
        report(f"{model} + rules + similarity", rows, cv(np.hstack([rules, sem, sim])))
