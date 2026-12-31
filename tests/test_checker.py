"""Run with: python -m pytest"""
import json
import pathlib

import pytest

from groundcheck.__main__ import main, missing_facts
from groundcheck.checker import Checker, quantities
from groundcheck.text import sentences, units

ROOT = pathlib.Path(__file__).resolve().parents[1]
POLICY = (ROOT / "examples/policy.txt").read_text(encoding="utf-8")
CASES = json.loads((ROOT / "examples/cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_example_cases(case):
    checker = Checker(POLICY)
    assert [checker.check(s).verdict for s in sentences(case["answer"])] == case["expect"]


def test_a_contradiction_shows_both_values_and_the_evidence():
    v = Checker(POLICY).check("Refunds are available within 60 days of purchase with a receipt.")
    assert "60 days" in v.reason and "30 days" in v.reason
    assert v.evidence == "Refunds are available within 30 days of purchase with a receipt."


def test_units_and_typographic_characters_do_not_matter():
    assert quantities("two weeks")[0].value == quantities("14\u202fdays")[0].value
    assert Checker(POLICY).check("Refunds take 5\u202fworking days.").verdict == "supported"


def test_clause_numbers_are_not_quantities():
    assert quantities("See clause 5.1 and issue #31.") == []


def test_saying_the_reference_is_silent_is_not_flagged():
    assert Checker(POLICY).check("The document does not mention parking.").verdict == "supported"


def test_tables_keep_their_headers():
    text = "| Plan | Price |\n| --- | --- |\n| Basic | 5 |\n| Pro | 12 |"
    assert [u for u, _ in units(text)] == ["Plan: Basic; Price: 5", "Plan: Pro; Price: 12"]


def test_required_facts_left_out():
    facts = ["Refunds are available within 30 days.", "A receipt is needed."]
    assert missing_facts("Refunds are available within 30 days.", facts) == ["A receipt is needed."]


def test_empty_inputs_do_not_crash():
    assert Checker("").check("Refunds take 5 days.").verdict == "unsupported"
    assert sentences("") == []


def test_command_line(tmp_path, capsys):
    (tmp_path / "ref.txt").write_text(POLICY, encoding="utf-8")
    (tmp_path / "ans.txt").write_text("Gift cards can be returned.", encoding="utf-8")
    assert main([str(tmp_path / "ref.txt"), str(tmp_path / "ans.txt"), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["claims"][0]["verdict"] == "contradicted"


@pytest.mark.xfail(reason="known limit: self-contradiction inside one sentence", strict=True)
def test_known_miss_self_contradiction():
    v = Checker("Only the workspace owner can cancel a Team plan.").check("As an admin you can cancel the plan, but only the workspace owner can do so.")
    assert v.verdict == "contradicted"
