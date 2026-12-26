import pytest

from app.services.message_analyzer import analyze_message


def keys(text):
    return {f.key for f in analyze_message(text)[1]}


@pytest.mark.parametrize("text,key", [
    ("Pay a registration fee of Rs 500.", "upfront_payment"), ("Reply within 2 hours.", "urgency"),
    ("Share your OTP to continue.", "sensitive_info"), ("Guaranteed placement for all.", "suspicious_promise"),
    ("Selected without interview.", "unusual_process"),
    ("Do not miss this, pay the security deposit today.", "upfront_payment"),
    ("No experience needed but pay the training fee.", "upfront_payment"),
])
def test_detects(text, key):
    assert key in keys(text)


@pytest.mark.parametrize("text", [
    "We never ask candidates to pay any fee.", "There is no registration fee.", "Do not share your OTP with anyone.",
    "Monthly stipend of Rs. 30,000.", "A security deposit is not required.",
])
def test_no_false_positive(text):
    assert not keys(text) & {"upfront_payment", "sensitive_info"}


def test_entities():
    entities, _ = analyze_message("Join Infosys as Software Engineer Intern. Mail hr@infosys.com or see https://infosys.com/careers.")
    assert entities["company_name"] == "Infosys"
    assert entities["email_address"] == "hr@infosys.com"
    assert entities["urls"] == ["https://infosys.com/careers"]


def test_rupee_abbreviation_does_not_split_sentence():
    _, findings = analyze_message("Pay a registration fee of Rs. 2,500 today.")
    assert "Rs. 2,500" in findings[0].excerpt
