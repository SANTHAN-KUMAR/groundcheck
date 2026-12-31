"""Ask each model every benchmark question. Resumable; one JSON line per answer.

  python research/generate.py groq  openai/gpt-oss-20b
  python research/generate.py local qwen3-8b

Groq: the key comes from GROQ_API_KEY or ~/.groq/keys.json. One key only, and the
client waits when the API says to, so the provider's rate limit is respected.
"""
import json, os, pathlib, re, subprocess, sys, time
import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "results/answers"; OUT.mkdir(parents=True, exist_ok=True)
QUESTIONS, DOCS = ROOT / "data/questions.json", ROOT / "data/docs"
SYSTEM = ("You are a customer support assistant. Answer the customer's question using the "
          "reference document. Reply in plain sentences, in at most 120 words.")
TEMPERATURE, SEED, MAX_TOKENS, PORT = 0.7, 7, 1200, 8123

def groq_key():
    if os.environ.get("GROQ_API_KEY"): return os.environ["GROQ_API_KEY"]
    return json.loads((pathlib.Path.home() / ".groq/keys.json").read_text(encoding="utf-8"))["keys"][0]

def ask(url, headers, model, doc, question, extra):
    body = {"model": model, "temperature": TEMPERATURE, "seed": SEED, "max_tokens": MAX_TOKENS, **extra,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": f"Reference document:\n\n{doc}\n\nCustomer question: {question}"}]}
    for attempt in range(8):
        t0 = time.time()
        r = requests.post(url + "/chat/completions", headers=headers, json=body, timeout=300)
        if r.status_code == 429:
            wait = float(r.headers.get("retry-after", 20))
            if wait > 180: raise SystemExit(f"{model}: quota reached, retry in {wait:.0f}s. Rerun later to resume.")
            time.sleep(wait + 1); continue
        if r.status_code >= 500: time.sleep(5 * (attempt + 1)); continue
        if not r.ok: raise SystemExit(f"{model}: HTTP {r.status_code} {r.text[:300]}")
        d = r.json(); text = d["choices"][0]["message"].get("content") or ""
        return re.sub(r"<think>.*?</think>\s*", "", text, flags=re.S).strip(), d.get("usage", {}), round(time.time() - t0, 2), d["choices"][0].get("finish_reason")
    raise SystemExit(f"{model}: gave up after repeated errors")

def main(kind, model):
    path = OUT / (model.replace("/", "_") + ".jsonl")
    done = {json.loads(l)["id"] for l in path.open(encoding="utf-8")} if path.exists() else set()
    server = None
    if kind == "groq":
        url, headers = "https://api.groq.com/openai/v1", {"Authorization": "Bearer " + groq_key()}
        extra = {"reasoning_effort": "low"} if "gpt-oss" in model else {"reasoning_effort": "none"} if "qwen" in model else {}
        info = {"provider": "groq"}
    else:
        cfg = json.loads((ROOT / "research/local/models.json").read_text(encoding="utf-8"))
        url, headers, extra = f"http://127.0.0.1:{PORT}/v1", {}, cfg[model].get("extra", {"chat_template_kwargs": {"enable_thinking": False}})
        args = [cfg["server"], "-m", cfg[model]["path"], "-ngl", "99", "-c", str(cfg[model].get("ctx", 4096)), "--port", str(PORT), "--host", "127.0.0.1", "--jinja", "-np", "1"]
        info = {"provider": "llama.cpp b13265", "gguf_sha256": cfg[model]["sha256"]}
        server = subprocess.Popen(args, stdout=open(ROOT / "research/local/server.log", "w"), stderr=subprocess.STDOUT)
        for _ in range(150):
            if server.poll() is not None: raise SystemExit("local server stopped; see research/local/server.log")
            try:
                if requests.get(f"http://127.0.0.1:{PORT}/health", timeout=2).ok: break
            except requests.RequestException: pass
            time.sleep(1)
        else: server.kill(); raise SystemExit("local server did not start")
    try:
        qs = json.loads(QUESTIONS.read_text(encoding="utf-8"))
        # Question types most likely to cause hallucination go first, then round-robin over
        # documents, so a run cut short by a daily quota is still balanced and useful.
        first = {"unanswerable": 0, "false_premise": 1}
        order = sorted(((d, i) for d in qs for i in range(len(qs[d]))), key=lambda x: (first.get(qs[x[0]][x[1]][0], 2), x[1], x[0]))
        n = 0
        with path.open("a", encoding="utf-8") as f:
            for did, i in order:
                aid = f"{did}/{i}/{model.split('/')[-1]}"
                if aid in done: continue
                qtype, q = qs[did][i]
                text, usage, secs, fin = ask(url, headers, model, (DOCS / f"{did}.md").read_text(encoding="utf-8"), q, extra)
                f.write(json.dumps(dict(id=aid, doc=did, qtype=qtype, question=q, model=model, answer=text, seconds=secs, finish=fin,
                        usage={k: usage.get(k) for k in ("prompt_tokens", "completion_tokens")},
                        config={"temperature": TEMPERATURE, "seed": SEED, "max_tokens": MAX_TOKENS, **info, **extra}), ensure_ascii=False) + "\n")
                f.flush(); n += 1
        print(f"{model}: {n} new, {len(done) + n} total")
    finally:
        if server: server.terminate()

if __name__ == "__main__": main(*sys.argv[1:3])
