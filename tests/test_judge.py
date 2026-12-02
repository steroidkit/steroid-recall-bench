from harness import judge


def test_answerable_questions_tell_the_judge_that_abstaining_is_wrong():
    p = judge.build_prompt({"key": "k", "qtype": "fact", "question": "Which script seeds the DB?", "gold": "/tmp/seed.sh", "answer": "I don't know."})
    assert "IS answerable" in p and "INCORRECT" in p and "/tmp/seed.sh" in p and "I don't know." in p


def test_unanswerable_questions_expect_abstention():
    p = judge.build_prompt({"key": "k", "qtype": "unanswerable", "question": "Which cloud runs CI?", "gold": "Not discussed", "answer": "It runs on AWS."})
    assert "can NOT be answered" in p and "IS answerable" not in p
