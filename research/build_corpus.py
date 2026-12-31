"""Copy the openly licensed excerpts into data/docs and write data/manifest.json.

Upstream file locations on this machine live in research/local/sources.json, which is
not published. Everyone else gets the finished documents plus their checksums.
"""
import hashlib, json, pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS, LIC = ROOT / "data/docs", ROOT / "data/licenses"
LOCAL = json.loads((ROOT / "research/local/sources.json").read_text(encoding="utf-8"))

# id: (difficulty, split, domain, licence, upstream, first line of excerpt, line that ends it)
OPEN = {
 "open_channels":  ("moderate","dev","software release","BSD-3-Clause","github.com/flutter/flutter docs/releases/Flutter-build-release-channels.md",None,"## See also"),
 "open_cherrypick":("moderate","test","software process","BSD-3-Clause","github.com/flutter/flutter docs/releases/Flutter-Cherrypick-Process.md","## Goal","### This is my first cherry-pick"),
 "open_android":   ("moderate","test","software versions","BSD-3-Clause","github.com/flutter/flutter docs/contributing/Android-API-And-Related-Versions.md",None,"### compileOptions and kotlinOptions"),
 "open_branches":  ("hard","dev","software support","Apache-2.0","github.com/Mbed-TLS/mbedtls BRANCHES.md",None,None),
 "open_llamacpp":  ("hard","test","security policy","MIT","github.com/ggml-org/llama.cpp SECURITY.md","## Reporting a vulnerability","## Using llama.cpp securely"),
 "open_bridge":    ("hard","dev","security policy","MIT","github.com/d-kavinraja/openbridge SECURITY.md",None,None),
 "open_zerocopy":  ("challenging","test","software policy","BSD-2-Clause OR Apache-2.0 OR MIT","github.com/google/zerocopy POLICIES.md","# Zerocopy's Policies",None),
 "open_libc":      ("moderate","dev","contributing guide","MIT OR Apache-2.0","github.com/rust-lang/libc CONTRIBUTING.md",None,"### Source links"),
 "open_conduct":   ("easy","test","community rules","CC-BY-4.0","Contributor Covenant 2.x, enforcement guidelines","## Enforcement Guidelines","## Attribution"),
 "gov_faers_faq":  ("challenging","test","government data","Public domain (US FDA)","FDA FAERS quarterly data extract, FAQs.pdf (Oct 2024), questions 1-12","1. Why doesn","13. Why is"),
 "gov_faers_readme":("hard","dev","government data","Public domain (US FDA)","FDA FAERS quarterly data extract, Readme.pdf (Feb 2022), sections A-B","A. INTRODUCTION\nYou are","C. CAVEATS for Users who are Converting from LAERS to FAERS\nThe following"),
}
SYN = {
 "syn_returns":("easy","dev","retail"), "syn_shipping":("easy","test","retail"),
 "syn_warranty":("moderate","test","consumer goods"), "syn_subscription":("moderate","dev","software billing"),
 "syn_leave":("moderate","dev","human resources"), "syn_baggage":("moderate","test","travel"),
 "syn_hotel":("hard","dev","travel"), "syn_claims":("hard","test","insurance"),
 "syn_loyalty":("hard","test","retail"), "syn_retention":("challenging","dev","data governance"),
 "syn_sop":("challenging","dev","industrial safety"),
}

def read(p):
    if p.lower().endswith(".pdf"):
        t = subprocess.run(["pdftotext", "-enc", "UTF-8", p, "-"], capture_output=True).stdout.decode("utf-8", "replace")
        t = re.sub(r"\n\s*\d{1,2}\s*\n+\f?", "\n", t).replace("\f", "\n")       # page numbers
        return re.sub(r"\n{3,}", "\n\n", t.replace("\r", ""))
    return pathlib.Path(p).read_text(encoding="utf-8").replace("\r", "")

manifest = []
for did, (diff, split, dom, lic, up, a, b) in OPEN.items():
    t = read(LOCAL[did])
    if a: assert a in t, (did, a); t = t[t.index(a):]
    if b: assert b in t, (did, b); t = t[:t.index(b)]
    t = re.sub(r"<!--.*?-->\n*", "", t, flags=re.S).strip() + "\n"
    (DOCS / f"{did}.md").write_text(t, encoding="utf-8", newline="\n")
    manifest.append(dict(id=did, difficulty=diff, split=split, domain=dom, license=lic, source=up, synthetic=False))
sop = "\n\n".join(read(p) for p in LOCAL["syn_sop"])
sop = re.sub(r"\n?SOP-MECH-\d+ [^\n|]*\| page \d+\n?|\n?Plant Equipment Register Extract \| page \d+\n?", "\n", sop)
(DOCS / "syn_sop.md").write_text(sop.strip() + "\n", encoding="utf-8", newline="\n")
for did, (diff, split, dom) in SYN.items():
    src = "ClawCal synthetic corpus (author's own work)" if did == "syn_sop" else "Written for this benchmark"
    manifest.append(dict(id=did, difficulty=diff, split=split, domain=dom, license="Project licence", source=src, synthetic=True))
for m in manifest:
    t = (DOCS / f"{m['id']}.md").read_text(encoding="utf-8")
    m.update(words=len(t.split()), sha256=hashlib.sha256(t.encode()).hexdigest())
    bad = re.findall(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|\bgsk_\w+|\bsk-\w{20,}", t)
    if bad: print("CHECK", m["id"], set(bad))
manifest.sort(key=lambda m: (m["split"], m["id"]))
(ROOT / "data/manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
for name, src in LOCAL["licenses"].items():
    (LIC / name).write_text(pathlib.Path(src).read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
for m in manifest: print(f"{m['split']:4} {m['difficulty']:11} {m['words']:5}w {m['id']:17} {m['license']}")
