"""How far can rules alone go, and what does combining them with the other methods buy?

Needs numpy and scikit-learn. Uses saved labels, NLI scores and LLM verdicts; runs no model.
"""
import collections, csv, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
import bench, label
from groundcheck import checker as g
from groundcheck.text import normalise

CK = {p.stem: g.Checker(p.read_text(encoding="utf-8")) for p in (ROOT / "data/docs").glob("*.md")}
VERB = re.compile(r"\b(?:can|cannot|may|will|must|shall|should|is|are|was|were|has|have|gets?|costs?|takes?|needs?|requires?|appl(?:y|ies)|do|does|starts?|began|includes?)\b", re.I)
LIMIT = re.compile(r"\b(?:if|unless|when|where|within|after|before|until|once|only|except|provided|during|between|for|from|by|with|without)\b", re.I)

def share(a, b): return len(a & b) / len(a) if a else 1.0

def word_signals(r):
    c = CK[r["doc"]]; v = c._rules(r["claim"], r["question"]); s = normalise(r["claim"]); w = g.terms(s); ts = set(w)
    rk = c._rank_claim(s, r["question"]); top = [x for x, _ in rk[:4]] + [0] * 4; i = rk[0][1]; u = c.units[i]; ut = c.unit_terms[i]
    new = [x for x in ts if x not in c.idf]; q = g.quantities(s); pairs = set(zip(w, w[1:])); tot = sum(map(c.weight, ts)) or 1
    seq = [g.terms(x) for x in c.units]
    return [v.score, *top[:4], top[0] - top[1], len(ts), len(w), len(new), share(ts, ts - set(c.idf)), sum(map(c.weight, new)) / tot, share(ts, ut), share(ut, ts),
            share(ts, set(g.terms(r["question"]))), len(q), sum(not any(g._same(a, b) for b in c.all_quantities) for a in q),
            sum(not any(g._same(a, b) for b in c.unit_quantities[i]) for a in q), len(g._NEG.findall(s)), len(g._NEG.findall(u)),
            abs(len(g._NEG.findall(s)) % 2 - len(g._NEG.findall(u)) % 2), max((share(pairs, set(zip(x, x[1:]))) for x in seq), default=0),
            *(bool(p.search(t)) for p in (g._CONDITION, g._SOFT) for t in (s, u)), bool(g._ABSOLUTE.search(s)), bool(g._SILENCE.search(s)),
            len(u.split()), len(c.units), v.hard, *(v.verdict == x for x in ("supported", "partial", "contradicted", "unsupported"))]

def frame(s, context=""):
    """Who, action, condition and amounts, split at the first verb and the first limiting word."""
    s = normalise(s); m = VERB.search(s); who, rest = (s[:m.start()], s[m.start():]) if m else ("", s)
    k = LIMIT.search(rest); act, cond = (rest[:k.start()], rest[k.start():]) if k else (rest, "")
    return set(g.terms(who)) or set(g.terms(context)), set(g.terms(act)), set(g.terms(cond)), g.quantities(s), bool(g._NEG.search(act)), set(g.terms(s))

def fact_signals(r):
    c = CK[r["doc"]]; who, act, cond, q, neg, everything = frame(r["claim"], r["question"]); rows = []
    for _, i in c._rank_claim(normalise(r["claim"]), r["question"])[:6]:
        w2, a2, c2, q2, n2, all2 = frame(c.units[i], c.headings[i]); all2 = all2 | c.context[i]
        rows.append([share(who, w2 | c.context[i]), share(act, a2), share(cond, c2), share(who, all2), share(act, all2), share(cond, all2),
                     float(np.mean([any(g._same(a, b) for b in q2) for a in q])) if q else 1.0, float(neg == n2), share(c2, everything)])
    R = np.array(rows); b = int(np.argmax(R[:, 3:7].sum(1)))
    return [*R[b], *R.max(0), R[:, 3:7].min(1).max(), R[b, 3:7].min(), len(cond), len(who), float(bool(q))]

def learn(X, y, groups, model):
    """Each document is scored by a model fitted on the others."""
    return cross_val_predict(model, X, y, groups=groups, cv=LeaveOneGroupOut(), method="predict_proba")[:, 1]

forest = lambda seed=0: RandomForestClassifier(300, min_samples_leaf=3, class_weight="balanced", n_jobs=4, random_state=seed)
flag = lambda rows: np.array([r["label"] != "supported" for r in rows])

if __name__ == "__main__":
    dev, test = label.load("dev"), label.load("test"); rows = dev + test; y = flag(rows); docs = np.array([r["doc"] for r in rows])
    for r in rows: r["v"] = CK[r["doc"]]._rules(r["claim"], r["question"])
    print(f"1. Rules as they are, {len(rows)} sentences: F1 {f1_score(y, [r['v'].verdict != 'supported' for r in rows]):.2f}")
    X = np.array([word_signals(r) for r in rows], float)
    for name, m in (("random forest", forest()), ("boosted trees", HistGradientBoostingClassifier(max_depth=3, learning_rate=.05, max_iter=150, l2_regularization=5, random_state=0))):
        p = learn(X, y, docs, m); print(f"2. {name} on {X.shape[1]} word-level signals: F1 {f1_score(y, p >= .5):.2f}, best cut-off chosen afterwards {max(f1_score(y, p >= k) for k in np.linspace(.05, .95, 91)):.2f}")
    n = len(dev); F = np.array([fact_signals(r) for r in dev], float)
    for name, Z in (("word signals", X[:n]), ("structured facts", F), ("both", np.hstack([X[:n], F]))):
        print(f"3. development only, {name}: AUC {np.mean([roc_auc_score(y[:n], learn(Z, y[:n], docs[:n], forest(s))) for s in range(3)]):.3f}")
    truth, size, groups = {r["id"]: r["label"] for r in test}, collections.Counter(r["label"] for r in test), collections.defaultdict(list)
    for r in csv.DictReader((ROOT / "data/audit_sheet.csv").open(encoding="utf-8-sig")): groups[truth[r["id"]]].append(r["your_label"] != "supported")
    hit = sum(np.mean(v) * size[k] for k, v in groups.items() if k != "supported"); false = np.mean(groups["supported"]) * size["supported"]; bad = len(test) - size["supported"]
    print(f"4. second labelling scored against the original labels: F1 {2 * hit / (hit + false + bad):.2f} (from 60 claims, weighted to the real mix)")

    pred = json.loads((ROOT / "results/predictions.test.json").read_text(encoding="utf-8"))["claims"]
    for r in test: r["clear"] = r["v"].verdict != "supported" and not r["v"].hard and pred[r["id"]]["entail"] >= .7
    show = lambda name, f, ask: print(f"   {name:58} F1 {bench.metrics([dict(r, pred=f(r)) for r in test])['f1']:.2f}  LLM reads {sum(map(ask, test)) / len(test):4.0%}  " +
                                      "caught {recall:.0%}, false alarms {fpr:.0%}, contradictions passed {contradictions_passed}".format(**bench.metrics([dict(r, pred=f(r)) for r in test])))
    print("5. combinations on the held-out test split")
    show("rules", lambda r: r["v"].verdict, lambda r: False)
    show("rules, NLI clears soft flags", lambda r: "supported" if r["clear"] else r["v"].verdict, lambda r: False)
    for judge in ("gpt", "gemini"):
        J = {}
        for f in (ROOT / "results/judge").glob(f"{judge}.alone.test.*.json"): J |= json.loads(f.read_text(encoding="utf-8"))["labels"]
        llm = lambda r: "supported" if J[r["id"]] == "skip" else J[r["id"]]
        flagged = lambda r: r["v"].verdict != "supported"
        show(f"{judge} reviews what rules and NLI still flag", lambda r: llm(r) if flagged(r) and not r["clear"] else "supported", lambda r: flagged(r) and not r["clear"])
        show(f"{judge} reviews every flag", lambda r: llm(r) if flagged(r) else "supported", flagged)
        for t in (.9, .999):
            ask = lambda r, t=t: flagged(r) or r["v"].score < t
            show(f"{judge} reviews flags and approvals matching under {t:.0%}", lambda r, ask=ask: llm(r) if ask(r) else "supported", ask)
        show(f"{judge} reads everything", llm, lambda r: True)
