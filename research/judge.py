"""LLM-as-a-judge runs through the command-line tools already signed in on this machine.

  judge.py <split> <gemini|gpt|claude> <alone|rules|nli|hybrid> [doc ...]

One call per document, holding every sampled claim for it. The tool runs in an empty temporary folder
so it cannot see this repository or its labels. Prompts and raw replies are kept in results/judge/.
"""
import json, pathlib, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "research")]
from groundcheck.text import sentences

NAMES = {"gemini": "gemini-4-carbon-low", "gpt": "gpt-6.3-astra (medium)", "claude": "claude-sonnet-5-6"}
RULES = """You check whether an AI assistant's statements are grounded in a reference document.
Judge each numbered claim ONLY against the document, not against general knowledge. Labels:
- supported: the document states it, or it follows by simple arithmetic or by applying one stated rule to the facts in the question. Correctly saying the document does not cover something is supported.
- partial: the core is in the document, but a detail is added, dropped or overstated so a reader would be misled.
- contradicted: the document says something that cannot be true if the claim is true. A wrong number, date, condition or polarity is contradicted.
- unsupported: the document neither supports nor rules it out.
- skip: not a claim (a greeting, an offer of help, a heading, or a restatement of the question).
Do not use any tools. Reply with only a JSON object mapping each claim number to its label, like {"1": "supported", "2": "partial"}."""

def claims(split):
    """Every sentence of every sampled answer, without labels, grouped by document."""
    sample = json.loads((ROOT / "data/labels/sample.json").read_text(encoding="utf-8")); out = {}
    for name, ids in sorted(sample.items()):
        stem, sp = name.rsplit(".", 1)
        if sp != split: continue
        rows = {"/".join(r["id"].split("/")[:2]): r for r in map(json.loads, (ROOT / f"results/answers/{stem}.jsonl").open(encoding="utf-8"))}
        for i in ids:
            for k, s in enumerate(sentences(rows[i]["answer"])):
                out.setdefault(rows[i]["doc"], []).append(dict(id=f"{stem}:{i}/{k}", doc=rows[i]["doc"], question=rows[i]["question"], claim=s))
    return out

def hints(split, rows, mode):
    """What the judge is told by the automatic checks, taken from the frozen predictions."""
    if mode == "alone": return [""] * len(rows)
    pred = json.loads((ROOT / f"results/predictions.{split}.json").read_text(encoding="utf-8"))["claims"]; out = []
    for r in rows:
        p, bits = pred[r["id"]], []
        if mode in ("rules", "hybrid"): bits.append(f"rule-based check: {p['rules']} ({p['reason']}) nearest text: \"{p['evidence'][:160]}\"")
        if mode in ("nli", "hybrid"): bits.append(f"entailment model: {p['entail']:.2f} that the text supports it")
        out.append("\n   [automatic evidence, may be wrong - " + "; ".join(bits) + "]")
    return out

def call(judge, prompt):
    with tempfile.TemporaryDirectory(prefix="judge_", ignore_cleanup_errors=True) as d:
        if judge == "gemini": cmd, inp = ["agy", "--model", NAMES[judge], "--new-project", "--no-server", "-p", prompt], None
        elif judge == "gpt": cmd, inp = ["codex", "exec", "--sandbox", "read-only", "--ephemeral", "-"], prompt
        else: cmd, inp = ["claude", "-p", "--model", NAMES[judge], "--tools", "", "--strict-mcp-config", "--setting-sources", ""], prompt
        subprocess.run(["git", "init", "-q", "."], cwd=d)     # codex only runs inside a git folder
        t0 = time.time()
        r = subprocess.run(cmd, **({"input": inp} if inp else {"stdin": subprocess.DEVNULL}), cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=150)
        return r.stdout, r.stderr[-400:], round(time.time() - t0, 1)

def ask(split, judge, mode, doc, rows):
    """Labels for these claims, or a string saying what went wrong."""
    lines, q = [], None
    for n, (r, h) in enumerate(zip(rows, hints(split, rows, mode)), 1):
        if r["question"] != q: q = r["question"]; lines.append(f"\nCustomer question: {q}")
        lines.append(f"{n}. {r['claim']}{h}")
    prompt = f"{RULES}\n\n<document>\n{(ROOT / f'data/docs/{doc}.md').read_text(encoding='utf-8')}</document>\n\nClaims:\n" + "\n".join(lines)
    if judge == "gemini" and len(prompt) > 30000:       # Windows limits the length of a command line
        parts = [ask(split, judge, mode, doc, x) for x in (rows[: len(rows) // 2], rows[len(rows) // 2:])]
        bad = [x for x in parts if isinstance(x, str)]
        return bad[0] if bad else {"seconds": sum(x["seconds"] for x in parts), "labels": parts[0]["labels"] | parts[1]["labels"],
                                   **{k: "\n=====\n".join(x[k] for x in parts) for k in ("prompt", "reply")}}
    try: out, err, secs = call(judge, prompt)
    except subprocess.TimeoutExpired: return "timed out"
    found = re.findall(r"\{[^{}]*\}", out)
    try: lab = json.loads(found[-1])
    except (IndexError, ValueError): return f"no JSON in reply: {out[-200:]!r} {err!r}"
    lab = {str(k).strip(): str(v).strip().lower() for k, v in lab.items()}
    if set(lab) != {str(i) for i in range(1, len(rows) + 1)}: return f"labels for {len(lab)} of {len(rows)} claims"
    return dict(seconds=secs, prompt=prompt, reply=out, labels={r["id"]: lab[str(i)] for i, r in enumerate(rows, 1)})

def one(split, judge, mode, doc, rows):
    path = ROOT / f"results/judge/{judge}.{mode}.{split}.{doc}.json"
    if path.exists(): return doc, "cached"
    got = ask(split, judge, mode, doc, rows)
    if isinstance(got, str): return doc, got
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(judge=judge, model=NAMES[judge], mode=mode, doc=doc) | got, ensure_ascii=False, indent=1), encoding="utf-8")
    return doc, f"{len(rows)} claims in {got['seconds']}s"

if __name__ == "__main__":
    split, judge, mode, *only = sys.argv[1:]
    todo = [(d, r) for d, r in claims(split).items() if not only or d in only]
    with ThreadPoolExecutor(1 if judge == "gemini" else 3) as ex:
        for d, s in ex.map(lambda x: one(split, judge, mode, *x), todo): print(judge, mode, d, s, flush=True)
