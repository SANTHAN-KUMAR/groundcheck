"""Turn a reviewed-exceptions file into sentence labels.

data/labels/<stem>.<split>.txt lists only sentences that are NOT plainly supported, as
`doc/question/sentence label note`. Every other sentence in the reviewed answers was read
and judged supported. Which answers were reviewed is fixed in data/labels/sample.json.
"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from groundcheck.text import sentences

LABELS = {"supported", "partial", "contradicted", "unsupported", "skip"}

def load(split):
    sp = {m["id"]: m for m in json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))}
    out = []
    for path in sorted((ROOT / "data/labels").glob(f"*.{split}.txt")):
        stem = path.name[: -len(f".{split}.txt")]
        reviewed = set(json.loads((ROOT / "data/labels/sample.json").read_text(encoding="utf-8"))[f"{stem}.{split}"])
        ex = {}
        for l in path.read_text(encoding="utf-8").splitlines():
            if not l.strip() or l.startswith("#"): continue
            k, lab, *note = l.split(maxsplit=2)
            assert lab in LABELS and k not in ex, l
            ex[k] = (lab, note[0] if note else "")
        rows = [json.loads(l) for l in (ROOT / f"results/answers/{stem}.jsonl").open(encoding="utf-8")]
        rows = [r for r in rows if "/".join(r["id"].split("/")[:2]) in reviewed]
        assert len(rows) == len(reviewed), f"{stem}: {len(rows)} answers but {len(reviewed)} in the sample"
        for r in rows:
            for i, s in enumerate(sentences(r["answer"])):
                k = f"{r['doc']}/{r['id'].split('/')[1]}/{i}"
                lab, note = ex.pop(k, ("supported", ""))
                if lab != "skip":
                    out.append(dict(id=f"{stem}:{k}", doc=r["doc"], question=r["question"], qtype=r["qtype"], model=stem, claim=s,
                                    label=lab, note=note, difficulty=sp[r["doc"]]["difficulty"], origin="natural"))
        assert not ex, f"{stem}: labels for unknown sentences {list(ex)}"
    return out

def controlled(split):
    import csv
    sp = {m["id"]: m for m in json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))}
    with (ROOT / "data/controlled.psv").open(encoding="utf-8") as f:
        return [dict(id=f"controlled:{i}", doc=r["doc"], question="", claim=r["claim"], label=r["label"], category=r["category"],
                     difficulty=sp[r["doc"]]["difficulty"], origin="controlled")
                for i, r in enumerate(csv.DictReader(f, delimiter="|", quoting=csv.QUOTE_NONE)) if sp[r["doc"]]["split"] == split]
