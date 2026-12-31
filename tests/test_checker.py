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


@pytest.mark.parametrize("claim, expected", [
    ("Sale items can be refunded.", "contradicted"),
    ("Sale items cannot be refunded.", "supported"),
    ("Sale items can be exchanged.", "supported"),
    ("Sale items cannot be exchanged.", "contradicted"),
])
def test_negation_in_a_contrast_applies_only_to_the_second_action(claim, expected):
    v = Checker(POLICY).check(claim)
    assert v.verdict == expected
    assert v.evidence == "Sale items can be exchanged but not refunded."


def test_false_claim_of_silence():
    v = Checker(POLICY).check("The policy does not mention refunds.")
    assert v.verdict == "contradicted"
    assert "Refunds" in v.evidence
    assert Checker(POLICY).check("The policy does not mention refund deadlines for pets.").verdict != "contradicted"


def test_question_is_not_evidence_for_a_number():
    v = Checker(POLICY).check("Refunds are available within 60 days of purchase with a receipt.",
                              "Can I get a refund within 60 days?")
    assert v.verdict == "contradicted"
    assert "30 days" in v.evidence and "60 days" in v.reason


def test_question_does_not_displace_direct_evidence():
    v = Checker(POLICY).check("Refunds take 5 working days.", "Can I return gift cards?")
    assert v.verdict == "supported"
    assert "5 working days" in v.evidence


def test_nli_cites_the_full_passage_it_used():
    reference = "A pass is required. It costs ten dollars."

    def model(pairs):
        return [(float(passage == reference), 0, 0) for passage, _ in pairs]

    v = Checker(reference, model).check("Admission requires payment.")
    assert v.verdict == "supported"
    assert v.evidence == reference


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


def test_exclusive_role_cannot_be_undone_in_a_second_clause():
    v = Checker("Only the workspace owner can cancel a Team plan.").check("As an admin you can cancel the plan, but only the workspace owner can do so.")
    assert v.verdict == "contradicted"


@pytest.mark.parametrize("reference, paraphrase, changed", [
    ("Shipping takes five working days.", "Delivery takes 5 business days.",
     "Delivery takes 5 calendar days."),
    ("Only the owner may remove members.", "Members may be removed only by the owner.",
     "An assistant may remove members."),
    ("Passes cost $10 per month.", "Passes cost $10 a month.",
     "Passes cost $10 per year."),
    ("Applications close on 12 July.", "Applications close on July 12th.",
     "Applications close on 12 June."),
    ("You must submit a receipt to get a refund.", "A receipt is required for reimbursement.",
     "A receipt is not required for reimbursement."),
    ("A day pass costs $12.", "The price of a day pass is $12.",
     "A day pass costs $12 and includes lunch."),
    ("Access is available if approved.", "If approved, access is available.",
     "Access is available."),
])
def test_paraphrase_and_changed_fact(reference, paraphrase, changed):
    checker = Checker(reference)
    assert checker.check(paraphrase).verdict == "supported"
    assert checker.check(changed).verdict != "supported"


def test_unrelated_units_do_not_justify_an_amount():
    checker = Checker("Each crate weighs 2 kg. Each crate costs $10.")
    assert checker.check("Each crate weighs 20 kg.").verdict == "contradicted"
