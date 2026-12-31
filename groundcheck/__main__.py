"""Command line: python -m groundcheck REFERENCE ANSWER [--question TEXT] [--require FACTS] [--nli] [--json]"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from .checker import SUPPORTED, Checker
from .text import sentences

DEMO = pathlib.Path(__file__).resolve().parents[1] / "examples"


def missing_facts(answer: str, facts: list[str]) -> list[str]:
    """Required facts the answer leaves out: the same check with the roles swapped."""
    checker = Checker(answer)
    return [f for f in facts if checker.check(f).verdict != SUPPORTED]


def show(checker: Checker, answer: str, question: str) -> list:
    verdicts = [checker.check(s, question) for s in sentences(answer)]
    for v in verdicts:
        print(f"{v.verdict.upper():13} {v.claim}\n{'':13} why: {v.reason}")
        if v.evidence:
            print(f'{"":13} reference: "{v.evidence}"')
        print()
    return verdicts


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="groundcheck", description="Say which parts of an answer a reference document supports.")
    p.add_argument("reference", nargs="?", help="text or Markdown file with the reference document")
    p.add_argument("answer", nargs="?", help="file with the answer to check, or - to read it from standard input")
    p.add_argument("--question", default="", help="the question that was asked, if known")
    p.add_argument("--require", metavar="FILE", help="file of facts the answer must include, one per line")
    p.add_argument("--nli", action="store_true", help="also use the local NLI model (see README)")
    p.add_argument("--json", action="store_true", help="print JSON")
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    nli = None
    if a.nli:
        try:
            from .semantic import Nli
            nli = Nli()
        except (ImportError, FileNotFoundError) as e:
            p.error(f"--nli is not set up: {e}")
    if a.reference is None:
        checker = Checker((DEMO / "policy.txt").read_text(encoding="utf-8"), nli)
        print("No files given, so here are the example cases.\n")
        for case in json.loads((DEMO / "cases.json").read_text(encoding="utf-8")):
            print(f"== {case['name']}")
            show(checker, case["answer"], "")
        return 0
    if a.answer is None:
        p.error("give both a reference file and an answer file")
    checker = Checker(pathlib.Path(a.reference).read_text(encoding="utf-8"), nli)
    answer = sys.stdin.read() if a.answer == "-" else pathlib.Path(a.answer).read_text(encoding="utf-8")
    facts = [f.strip() for f in pathlib.Path(a.require).read_text(encoding="utf-8").splitlines() if f.strip()] if a.require else []
    left_out = missing_facts(answer, facts)
    if a.json:
        print(json.dumps({"claims": [checker.check(s, a.question).to_dict() for s in sentences(answer)], "left_out": left_out}, indent=1, ensure_ascii=False))
        return 0
    verdicts = show(checker, answer, a.question)
    for f in left_out:
        print(f"LEFT OUT      {f}")
    print(", ".join(f"{sum(v.verdict == k for v in verdicts)} {k}" for k in ("supported", "partial", "contradicted", "unsupported")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
