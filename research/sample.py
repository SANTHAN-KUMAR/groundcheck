"""Fix, once, which answers get labelled: a seeded draw of two answers per document and model.

qwen3-8b was labelled in full on dev. The draw is written to data/labels/sample.json and never redone.
"""
import json, pathlib, random
ROOT = pathlib.Path(__file__).resolve().parents[1]
out = ROOT / "data/labels/sample.json"
if out.exists(): raise SystemExit("sample already drawn")
sp = {m["id"]: m["split"] for m in json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))}
rng, picked = random.Random(20261231), {}
for p in sorted((ROOT / "results/answers").glob("*.jsonl")):
    ids = sorted(json.loads(l)["id"] for l in p.open(encoding="utf-8"))
    for split in ("dev", "test"):
        keep = []
        for d in sorted(x for x in sp if sp[x] == split):
            mine = [i for i in ids if i.startswith(d + "/")]
            keep += mine if (p.stem, split) == ("qwen3-8b", "dev") else rng.sample(mine, min(2, len(mine)))
        picked[f"{p.stem}.{split}"] = ["/".join(k.split("/")[:2]) for k in keep]
out.write_text(json.dumps(picked, indent=1) + "\n", encoding="utf-8")
print({k: len(v) for k, v in picked.items()})
