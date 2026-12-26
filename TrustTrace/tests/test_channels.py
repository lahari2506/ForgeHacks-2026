import pytest

from conftest import sample

EMAIL = {"input_channel": "email", "sender_email": "hr.infosys@gmail.com", "subject": "Urgent: Infosys Internship",
         "message": "You are selected at Infosys. Pay the registration fee within 2 hours.",
         "url": "https://infosys-jobs.example/apply", "official_domain": "infosys.com"}
LINKEDIN = {"input_channel": "linkedin", "recruiter_name": "Meera Iyer", "claimed_company": "Infosys",
            "profile_url": "https://www.linkedin.com/in/meera-iyer-demo",
            "profile_info": "Talent partner. Hiring students.",
            "job_post": "Data Analyst Intern. No interview required.", "message": "Are you interested in this role?"}
WHATSAPP = {"input_channel": "whatsapp", "phone_number": "+91 90000 00000",
            "message": "Share your OTP immediately to confirm your slot. Visit https://jobs-confirm.example/x"}


def post(client, body):
    response = client.post("/api/analyze", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def rows(report):
    return {r["label"]: r["value"] for r in report["entities"]["channel_evidence"]}


def keys(report):
    return {f["key"] for f in report["findings"]}


def nodes(report):
    return {n["type"] for n in report["graph"]["nodes"]}


def test_email_channel(client):
    r = post(client, EMAIL)
    assert r["input_channel"] == "email"
    e = rows(r)
    assert (e["Sender email"], e["Sender domain"], e["Subject"]) == (
        "hr.infosys@gmail.com", "gmail.com", "Urgent: Infosys Internship")
    assert e["Attachments"] is None and "Phone number" not in e
    assert {"upfront_payment", "urgency", "free_webmail"} <= keys(r)


def test_linkedin_channel(client):
    r = post(client, LINKEDIN)
    e = rows(r)
    assert r["input_channel"] == "linkedin"
    assert e["Company affiliation"] == "Infosys" and r["identity"]["company"]["status"] == "unverified"
    assert e["Profile link"] == LINKEDIN["profile_url"] and e["URLs"] is None
    assert not {"Sender email", "Sender domain", "Subject", "Email addresses in content"} & set(e)
    assert r["identity"]["email"]["value"] is None and "EmailDomain" not in nodes(r)
    assert keys(r) == {"unusual_process"} and not r["domain_reports"]


def test_whatsapp_channel(client):
    r = post(client, WHATSAPP)
    e = rows(r)
    assert r["input_channel"] == "whatsapp" and e["Phone number"] == "+91 90000 00000"
    assert not {"Sender email", "Subject", "Email addresses in content", "Profile link"} & set(e)
    assert {"sensitive_info", "urgency"} <= keys(r) and "upfront_payment" not in keys(r)
    assert e["Payment requests"] == "None detected"
    assert r["identity"]["email"]["value"] is None and "EmailDomain" not in nodes(r)


def test_missing_values_stay_unavailable(client):
    for channel in ("email", "linkedin", "whatsapp"):
        r = post(client, {"input_channel": channel, "message": "We have an opening. Interested?"})
        absent = {"email": "Sender email", "linkedin": "Company affiliation", "whatsapp": "Phone number"}[channel]
        assert rows(r)[absent] is None and r["risk_score"] == 0


def test_same_content_scores_the_same_on_every_channel(client):
    message = sample("fraud")["message"]
    reports = [post(client, {"message": message, "input_channel": c}) for c in ("email", "linkedin", "whatsapp")]
    assert len({r["risk_score"] for r in reports}) == 1
    assert len({tuple(sorted(keys(r))) for r in reports}) == 1
    for r in reports[1:]:
        e = rows(r)
        assert "Sender email" not in e and e["Email addresses in content"] == "infosys.recruitment.desk@gmail.com"
        assert not r["identity"]["email"]["is_sender"]
        relations = {edge["relation"] for edge in r["graph"]["edges"]}
        assert "MENTIONS_ADDRESS" in relations and "USES_ADDRESS" not in relations


def test_body_address_is_not_treated_as_email_sender(client):
    r = post(client, {"input_channel": "email", "message": "Send your CV to someone@gmail.com"})
    assert rows(r)["Sender email"] is None and not r["identity"]["email"]["is_sender"]


def test_fake_profile_link_is_analysed(client):
    r = post(client, {**LINKEDIN, "profile_url": "https://linkedin.com.profile-view.example/in/x"})
    assert r["domain_reports"]


@pytest.mark.parametrize("extra", [{"input_channel": "whatsapp", "subject": "x"},
                                   {"input_channel": "linkedin", "sender_email": "a@b.com"},
                                   {"input_channel": "email", "phone_number": "+91 90000 00000"},
                                   {"input_channel": "whatsapp", "phone_number": "call me"},
                                   {"input_channel": "email", "subject": "a\nFrom: b@c.com"}])
def test_invalid_channel_fields_rejected(client, extra):
    assert client.post("/api/analyze", json={"message": "hi", **extra}).status_code == 422
