"""Download the three small models used in the experiments, at fixed revisions, and record their checksums."""
import hashlib, json, os, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOME = pathlib.Path(os.environ.get("GROUNDCHECK_MODELS", ROOT / "models"))
MODELS = {  # name: (repository, revision prefix, weights file)
    "nli-xsmall": ("cross-encoder/nli-deberta-v3-xsmall", "a1508764", "onnx/model_quint8_avx2.onnx"),
    "nli-base": ("cross-encoder/nli-deberta-v3-base", "6c749ce3", "onnx/model_quint8_avx2.onnx"),
    "minilm": ("sentence-transformers/all-MiniLM-L6-v2", "1110a243", "onnx/model_quint8_avx2.onnx"),
}

def fetch(name):
    repo, rev, weights = MODELS[name]
    sha = requests.get(f"https://huggingface.co/api/models/{repo}", timeout=30).json()["sha"]
    assert sha.startswith(rev), f"{repo} has moved to {sha}; expected {rev}"
    d = HOME / name; d.mkdir(parents=True, exist_ok=True); rec = {"repo": repo, "revision": sha}
    for remote, local in ((weights, "model.onnx"), ("tokenizer.json", "tokenizer.json"), ("config.json", "config.json")):
        h = hashlib.sha256()
        with requests.get(f"https://huggingface.co/{repo}/resolve/{sha}/{remote}", stream=True, timeout=60) as r:
            r.raise_for_status()
            with (d / (local + ".part")).open("wb") as f:
                for b in r.iter_content(1 << 20): f.write(b); h.update(b)
        (d / (local + ".part")).replace(d / local); rec[local] = h.hexdigest()
    return name, rec

if __name__ == "__main__":
    want = sys.argv[1:] or list(MODELS); record = ROOT / "research/models.json"
    with ThreadPoolExecutor(3) as ex: out = dict(ex.map(fetch, want))
    known = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    for n in out: assert known.get(n, out[n]) == out[n], f"{n}: checksum differs from research/models.json"
    record.write_text(json.dumps(known | out, indent=1) + "\n", encoding="utf-8")
    for n in out: print(n, round(sum(p.stat().st_size for p in (HOME / n).iterdir()) / 1e6), "MB", json.loads((HOME / n / "config.json").read_text()).get("id2label"))
