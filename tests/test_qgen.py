import json
from pathlib import Path

from harness import qgen_validate as qv


def test_terms_and_body_only_logic():
    assert "regenerate" in qv.terms("We regenerate the lockfile")
    assert "the" not in qv.terms("the cat") and qv.terms("a an of") == set()


def test_norm_dedup_is_punctuation_and_case_insensitive():
    assert qv._norm("Which file did we change?") == qv._norm("which  file did we change")


def test_banned_phrases():
    assert qv.BANNED.search("In the session we fixed the build, what changed?")
    assert not qv.BANNED.search("What did we decide about the retry policy?")


def test_unanswerable_gold_is_the_single_canonical_string():
    assert qv.UNANS_GOLD.startswith("Not discussed in the past conversations")
    instr = Path(qv.Q / "DRAFTING-INSTRUCTIONS.md").read_text()
    assert qv.UNANS_GOLD in instr   # the drafting prompt and the validator must agree exactly
