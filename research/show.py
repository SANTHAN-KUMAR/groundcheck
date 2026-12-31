"""Print one model's answers as numbered sentences, for labelling: show.py <file stem> <dev|test> [doc prefix]"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from groundcheck.text import sentences
stem, split, pre = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""
sp = {m["id"]: m["split"] for m in json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))}
rows = [json.loads(l) for l in (ROOT / f"results/answers/{stem}.jsonl").open(encoding="utf-8")]
keep = set(json.loads((ROOT / "data/labels/sample.json").read_text(encoding="utf-8"))[f"{stem}.{split}"])
for r in sorted(rows, key=lambda r: r["id"]):
    if "/".join(r["id"].split("/")[:2]) in keep and r["doc"].startswith(pre):
        print(f"## {r['doc']}/{split and r['id'].split('/')[1]} Q: {r['question']}")
        for i, s in enumerate(sentences(r["answer"])): print(f"  {i} {s}")
