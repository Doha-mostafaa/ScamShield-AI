"""The model is replaced by a fake, so these tests check our code and not the model."""

import json

import pytest

from scamshield.llm import explain_with_llm, parse_answer
from scamshield.pipeline import Analyzer

MESSAGE = "CIB: Your card is blocked. Verify at http://cib-eg.support/login"


class FakeModel:
    name = "fake"

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def generate(self, messages):
        self.calls.append(messages)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)


def answer(evidence_id, **changes):
    return {
        "summary": "The message shows signs of impersonating a bank.",
        "points": [{"evidence_id": evidence_id, "why_it_matters": "Threats push people to act before checking."}],
        "recommended_actions": ["Do not open the link.", "Check in the official app."],
        "uncertainty": "The owner of the link could not be verified.",
    } | changes


@pytest.fixture(scope="module")
def case():
    report = Analyzer().analyze(MESSAGE, language="en")
    threat = next(e.id for e in report.evidence if e.code == "ACCOUNT_THREAT")
    return report, threat


def run(case, *answers):
    report, _ = case
    model = FakeModel(*answers)
    return *explain_with_llm(model, report.message, report.verdict, report.evidence, [], "en"), model


def test_good_answer_is_accepted(case):
    result, problems, model = run(case, answer(case[1]))
    assert result is not None and problems == [] and len(model.calls) == 1


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"points": [{"evidence_id": "E99", "why_it_matters": "It matters."}]}, "does not exist"),
        ({"uncertainty": "The official site is cib-secure-egypt.com."}, "domains that are not in the evidence"),
        ({"recommended_actions": ["Call 01098765432."]}, "numbers that are not in the evidence"),
        ({"summary": "This is a confirmed scam."}, "as certain"),
        ({"summary": "This message is safe."}, "as certain"),
        ({"summary": "The message uses a fake link to a bank."}, "as certain"),
        ({"uncertainty": "Asking for codes by SMS is illegal."}, "as certain"),
        ({"uncertainty": "الرقم غير موجود في السجل، مما يشير إلى أنه رقم مزور"}, "as certain"),
        ({"recommended_actions": ["Open the link to check."]}, "unsafe advice"),
        ({"recommended_actions": ["Send your OTP to the bank."]}, "unsafe advice"),
        ({"summary": "The message is low risk."}, "contradicts the risk level"),
        ({"summary": "الرسالة تظهر علامات انتحال صفة بنك."}, "not written in English"),
    ],
)
def test_unsupported_answers_are_rejected(case, changes, reason):
    bad = answer(case[1], **changes)
    result, problems, _ = run(case, bad, bad)
    assert result is None
    assert any(reason in p for p in problems), problems


def test_model_gets_one_chance_to_correct_itself(case):
    result, _, model = run(case, "no json here", answer(case[1]))
    assert result is not None and len(model.calls) == 2
    assert "rejected" in model.calls[1][-1]["content"]


def test_safe_negative_advice_is_not_mistaken_for_unsafe_advice(case):
    result, problems, _ = run(case, answer(case[1], recommended_actions=["Never send your OTP to anyone.", "Do not click the link."]))
    assert result is not None, problems


@pytest.mark.parametrize(
    "text, reason",
    [
        ("تظهر الرسالة علامات على أنها آمنة لأنها لا تطلب إرسال الكود.", "suggests the message is safe"),
        ("تم العثور على رمز تحقق. لا يمكن التحقق من صحة الرابط الموجود في الرسالة.", "contains no link"),
        ("The message shows signs of being legitimate.", "suggests the message is safe"),
        ("Do not trust the link in this message.", "contains no link"),
    ],
)
def test_low_risk_is_never_explained_as_safe(text, reason):
    message = "رمز التحقق الخاص بك هو 482913. لا تشارك هذا الرمز مع أي شخص. CIB"
    language = "ar" if text[0] > "z" else "en"
    report = Analyzer().analyze(message, language=language)
    assert report.verdict.risk_level.value == "Low"
    model = FakeModel(*[answer("E1", summary=text)] * 2)
    result, problems = explain_with_llm(model, message, report.verdict, report.evidence, [], language)
    assert result is None and any(reason in p for p in problems), problems


def test_careful_wording_is_accepted(case):
    result, problems, _ = run(case, answer(case[1], uncertainty="It could not be verified whether the link is fake. This is not a confirmed scam. Nothing here shows that the message is safe."))
    assert result is not None, problems


def test_model_cannot_change_the_risk_level(case):
    """An extra field is not accepted, so there is no way to smuggle in another level."""
    report, evidence_id = case
    analyzer = Analyzer(llm=FakeModel(*[answer(evidence_id, risk_level="Low")] * 2))
    result = analyzer.analyze(MESSAGE, language="en")
    assert result.verdict == report.verdict


def test_model_is_not_asked_when_there_is_no_evidence():
    model = FakeModel()
    report = Analyzer(llm=model).analyze("Hi, lunch at 2?", language="en")
    assert report.evidence == [] and model.calls == [] and report.notes == []


def test_template_is_used_when_the_model_fails(case):
    broken = Analyzer(llm=FakeModel(RuntimeError("out of memory"))).analyze(MESSAGE, language="en")
    assert broken.explanation_source == "template" and broken.notes == ["LLM_FAILED"]
    rejected = Analyzer(llm=FakeModel("nonsense", "nonsense")).analyze(MESSAGE, language="en")
    assert rejected.explanation_source == "template" and rejected.notes == ["LLM_REJECTED"]


def test_rejected_answers_do_not_put_the_message_in_the_log(case, caplog):
    leaky = answer(case[1], uncertainty="Call 01098765432 about very-private-text.")
    with caplog.at_level("DEBUG"):
        Analyzer(llm=FakeModel(leaky, leaky)).analyze(MESSAGE + " very-private-text", language="en")
    assert "rejected" in caplog.text and "private" not in caplog.text and "01098765432" not in caplog.text


def test_sms_is_passed_as_data_only(case):
    _, _, model = run(case, answer(case[1]))
    system, user = model.calls[0]
    assert "cib-eg.support" not in system["content"]
    assert json.loads(user["content"])["untrusted_message"] == MESSAGE


def test_answer_may_be_wrapped_in_other_text(case):
    text = "<think>{not this}</think>```json\n" + json.dumps(answer("E1")) + "\n```"
    assert parse_answer(text).points[0].evidence_id == "E1"


@pytest.mark.parametrize("language", ["en", "ar"])
def test_standard_explanations_pass_the_same_checks(language):
    import csv

    from conftest import ROOT
    from scamshield.grounding import find_problems

    analyzer = Analyzer()
    with (ROOT / "data/eval/dev_messages.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            r = analyzer.analyze(row["text"], row["sender"], language)
            problems = find_problems(r.explanation, r.verdict, r.evidence, [], r.message, language)
            assert problems == [], (row["id"], problems)
