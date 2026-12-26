"""Explainable heuristic scoring. The score is indicative, not a probability."""
from ..config import GROUP_CAPS, MALICIOUS_URL_FLOOR, SYNERGY_CAP, SYNERGY_PER_CHAIN, WEIGHTS
from .types import Finding

DISCLAIMER = ("This score is an indicative heuristic assessment using provisional weights. It is not a mathematical "
              "probability of fraud, and a low score does not prove an opportunity is safe.")

ACTIONS = {
    "upfront_payment": "Do not pay any registration, deposit or processing fee.",
    "sensitive_info": "Do not share OTPs, passwords, PINs or bank details. If you already did, contact your bank and change passwords.",
    "malicious_url": "Do not open the link. Report it to your placement cell and at cybercrime.gov.in (India).",
    "lookalike_domain": "Type the company's official website yourself instead of using the supplied link.",
    "free_webmail": "Ask for contact from an official company address.",
    "email_domain_mismatch": "Confirm the recruiter through the company's official careers page or switchboard.",
    "urgency": "Ignore the deadline pressure until you have verified the offer independently.",
    "unusual_process": "Ask for a formal interview process and a written offer on company letterhead.",
    "new_domain": "Treat the newly registered domain with caution and verify ownership.",
}


def category_for(score: int) -> str:
    if score >= 75:
        return "CRITICAL CONCERN"
    if score >= 50:
        return "HIGH CONCERN"
    if score >= 25:
        return "MODERATE CONCERN"
    return "LOW CONCERN"


def assess(findings: list[Finding], chains: list[dict], identity: dict, has_url: bool) -> dict:
    remaining = {name: cap for name, (_, cap) in GROUP_CAPS.items()}
    counted: set[str] = set()
    breakdown, total = [], 0.0
    for f in sorted(findings, key=lambda x: -WEIGHTS.get(x.key, 0) * x.confidence):
        base = WEIGHTS.get(f.key, 0)
        note = ""
        points = float(base)
        if f.key in counted:
            points, note = 0.0, "Already counted for another domain"
        elif f.evidence_type == "ai_interpretation":
            points, note = base * f.confidence * 0.8, "Scaled: AI interpretation without a verbatim quote"
        elif f.confidence < 0.7:
            points, note = base * f.confidence, "Scaled by low confidence"
        for group, (keys, _) in GROUP_CAPS.items():
            if f.key in keys:
                if points > remaining[group]:
                    points, note = remaining[group], f"Limited by the {group} signal cap"
                remaining[group] -= points
        counted.add(f.key)
        f.weight_applied = round(points, 1)
        total += points
        breakdown.append({"indicator": f.indicator_name, "base_weight": base, "applied": f.weight_applied, "note": note})
    if chains:
        bonus = min(SYNERGY_CAP, SYNERGY_PER_CHAIN * len(chains))
        total += bonus
        breakdown.append({"indicator": "Correlation synergy", "base_weight": SYNERGY_PER_CHAIN, "applied": bonus,
                          "note": ", ".join(c["title"] for c in chains)})
    if "malicious_url" in counted and total < MALICIOUS_URL_FLOOR:
        breakdown.append({"indicator": "Known-malicious floor", "base_weight": MALICIOUS_URL_FLOOR,
                          "applied": round(MALICIOUS_URL_FLOOR - total, 1), "note": "A blocklisted URL is at least High concern"})
        total = MALICIOUS_URL_FLOOR
    score = max(0, min(100, round(total)))

    email = identity["email"]["value"]
    severe = any(f.severity in ("high", "critical") for f in findings)
    inconclusive = score < 50 and not severe and not email and not has_url
    category = "INCONCLUSIVE" if inconclusive else category_for(score)

    evidence = sum([bool(email), has_url, identity["email"]["status"] != "unverified",
                    bool(identity["official_domains"]), len(findings) >= 2])
    confidence = "low" if inconclusive or evidence <= 1 else ("high" if evidence >= 4 else "medium")

    if inconclusive:
        summary = "There is not enough verifiable information to judge this opportunity either way."
    elif not findings:
        summary = "No fraud indicators were detected. This does not prove the opportunity is genuine."
    else:
        top = ", ".join(dict.fromkeys(f.indicator_name.lower() for f in sorted(findings, key=lambda x: -x.weight_applied)))
        summary = f"{len(findings)} indicator(s) found: {top}."
        if chains:
            summary += f" Correlated pattern(s): {', '.join(c['title'] for c in chains)}."

    actions = list(dict.fromkeys(ACTIONS[f.key] for f in findings if f.key in ACTIONS))
    if inconclusive:
        actions.append("Ask for the company name, an official email address, a job description and a link to the careers page.")
    actions.append("Verify the opening independently through the company's official website or your placement cell.")
    return {"risk_score": score, "risk_category": category, "is_inconclusive": inconclusive, "confidence_level": confidence,
            "score_breakdown": breakdown, "summary_explanation": summary, "recommended_actions": actions, "disclaimer": DISCLAIMER}
