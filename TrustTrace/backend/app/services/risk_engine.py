"""Explainable heuristic scoring. The score is indicative, not a probability."""
from ..config import GROUP_CAPS, MALICIOUS_URL_FLOOR, SYNERGY_CAP, SYNERGY_PER_CHAIN, WEIGHTS
from .types import Finding

WEIGHTS_NOTE = "Provisional illustrative weights — heuristic assessment, not a probability of fraud."
METRIC_EXPLANATIONS = {
    "risk_score": "Heuristic 0-100 total of detected suspicious signals. It is not a validated probability of fraud, "
                  "and 0 does not prove the offer is safe.",
    "classification": "The concern band for the score, or INCONCLUSIVE when there is too little to judge.",
    "evidence_confidence": "How strongly the available evidence supports the detected findings. High confidence does "
                           "not mean an offer is proven genuine; low confidence means more evidence is needed.",
}
LEAD_ACTIONS = {
    "CRITICAL CONCERN": "Stop engaging: send no money, documents or codes, and report this to your placement cell.",
    "HIGH CONCERN": "Pause the application until the company confirms this offer through its official channels.",
    "MODERATE CONCERN": "Resolve the flagged points with the company before sharing anything further.",
    "LOW CONCERN": "No action is urgent, but confirm the offer before sharing documents.",
    "INCONCLUSIVE": "Do not decide yet: collect more information first.",
}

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
    "url_domain_mismatch": "Apply only through the careers page on the company's official domain.",
    "suspicious_url": "Do not enter any details on the linked page.",
    "tls_issue": "Do not submit data to a site with a failing certificate.",
    "suspicious_promise": "Ask for the written terms behind any guaranteed job or income claim.",
}


def category_for(score: int) -> str:
    if score >= 75:
        return "CRITICAL CONCERN"
    if score >= 50:
        return "HIGH CONCERN"
    if score >= 25:
        return "MODERATE CONCERN"
    return "LOW CONCERN"


def executive_summary(category: str, score: int, findings: list[Finding], chains: list[dict]) -> str:
    if category == "INCONCLUSIVE":
        return ("This submission is INCONCLUSIVE: there is too little verifiable information to score it. "
                "Ask for an official email address, a job description and a careers-page link, then run it again.")
    if not findings:
        return (f"This submission is rated {category} ({score}/100) because no suspicious indicators were detected. "
                "That does not prove the offer, sender or website is genuine, so confirm it independently.")
    top = [f.indicator_name.lower() for f in sorted(findings, key=lambda x: -x.weight_applied)][:3]
    pattern = (f" They form {len(chains)} correlated attack pattern(s): {', '.join(c['title'] for c in chains)}."
               if chains else " They do not form a known multi-signal attack pattern.")
    return (f"This submission is rated {category} ({score}/100). "
            f"The strongest signals are: {', '.join(dict.fromkeys(top))}.{pattern}")


def reconcile(breakdown: list[dict], score: int, inconclusive: bool) -> dict:
    """Totals that add up exactly: pre_cap + cap_adjustment + rounding_adjustment == final_score."""
    def total(kind: str, field: str = "applied") -> float:
        return round(sum(r.get(field, 0) for r in breakdown if r.get("type", "indicator") == kind), 1)

    pre_cap = round(sum(r["applied"] for r in breakdown), 1)
    cap_adjustment = round(min(pre_cap, 100) - pre_cap, 1)
    return {
        "indicator_base_total": total("indicator", "base_weight"),
        "indicator_adjusted_total": total("indicator", "adjusted_weight"),
        "group_cap_reduction": total("indicator", "cap_reduction"),
        "indicator_subtotal": total("indicator"),
        "synergy_total": total("synergy"),
        "floor_adjustment": total("floor"),
        "pre_cap_subtotal": pre_cap,
        "cap_adjustment": cap_adjustment,
        "rounding_adjustment": round(score - (pre_cap + cap_adjustment), 1),
        "final_score": score,
        "displayed_score": None if inconclusive else score,
    }


def assess(findings: list[Finding], chains: list[dict], identity: dict, has_url: bool) -> dict:
    remaining = {name: cap for name, (_, cap) in GROUP_CAPS.items()}
    counted: set[str] = set()
    breakdown: list[dict] = []
    for f in sorted(findings, key=lambda x: -WEIGHTS.get(x.key, 0) * x.confidence):
        base = WEIGHTS.get(f.key, 0)
        notes = []
        adjusted = float(base)
        if f.key in counted:
            adjusted = 0.0
            notes.append("Already counted for another domain")
        elif f.evidence_type == "ai_interpretation":
            adjusted = base * f.confidence * 0.8
            notes.append("Scaled: AI interpretation without a verbatim quote")
        elif f.confidence < 0.7:
            adjusted = base * f.confidence
            notes.append("Scaled by low confidence")
        adjusted = round(adjusted, 1)
        points = adjusted
        for group, (keys, cap) in GROUP_CAPS.items():
            if f.key in keys:
                if points > remaining[group]:
                    points = remaining[group]
                    notes.append(f"Reduced by the {group} group cap of {cap}")
                remaining[group] = round(remaining[group] - points, 1)
        counted.add(f.key)
        f.weight_applied = round(points, 1)
        breakdown.append({"type": "indicator", "indicator": f.indicator_name, "base_weight": base,
                          "adjusted_weight": adjusted, "cap_reduction": round(adjusted - points, 1),
                          "applied": f.weight_applied, "note": "; ".join(notes)})
    synergy_left = SYNERGY_CAP
    for chain in chains:
        bonus = min(SYNERGY_PER_CHAIN, synergy_left)
        synergy_left -= bonus
        breakdown.append({"type": "synergy", "indicator": f"Correlation synergy: {chain['title']}",
                          "base_weight": SYNERGY_PER_CHAIN, "adjusted_weight": SYNERGY_PER_CHAIN,
                          "cap_reduction": SYNERGY_PER_CHAIN - bonus, "applied": bonus,
                          "note": "" if bonus == SYNERGY_PER_CHAIN else f"Reduced by the synergy cap of {SYNERGY_CAP}"})
    total = round(sum(r["applied"] for r in breakdown), 1)
    if "malicious_url" in counted and total < MALICIOUS_URL_FLOOR:
        lift = round(MALICIOUS_URL_FLOOR - total, 1)
        breakdown.append({"type": "floor", "indicator": "Known-malicious floor", "base_weight": MALICIOUS_URL_FLOOR,
                          "adjusted_weight": lift, "cap_reduction": 0, "applied": lift,
                          "note": "A blocklisted URL is at least High concern"})
        total = MALICIOUS_URL_FLOOR
    score = max(0, min(100, round(total)))

    email = identity["email"]["value"]
    severe = any(f.severity in ("high", "critical") for f in findings)
    inconclusive = score < 50 and not severe and not email and not has_url
    category = "INCONCLUSIVE" if inconclusive else category_for(score)

    evidence = sum([bool(email), has_url, identity["email"]["status"] != "unverified",
                    bool(identity["official_domains"]), len(findings) >= 2])
    confidence = "low" if inconclusive or evidence <= 1 else ("high" if evidence >= 4 else "medium")
    if not findings:
        # With nothing detected there are no findings for evidence to support strongly.
        confidence = "low" if inconclusive or evidence < 3 else "medium"

    if inconclusive:
        summary = "There is not enough verifiable information to judge this opportunity either way."
    elif not findings:
        summary = "No fraud indicators were detected. This does not prove the opportunity is genuine."
    else:
        top = ", ".join(dict.fromkeys(f.indicator_name.lower() for f in sorted(findings, key=lambda x: -x.weight_applied)))
        summary = f"{len(findings)} indicator(s) found: {top}."
        if chains:
            summary += f" Correlated pattern(s): {', '.join(c['title'] for c in chains)}."

    actions = [LEAD_ACTIONS[category]]
    actions += dict.fromkeys(ACTIONS[f.key] for f in findings if f.key in ACTIONS)
    if inconclusive:
        actions.append("Ask for the company name, an official email address, a job description and a link to the careers page.")
    actions.append("Verify the opening independently through the company's official website or your placement cell.")
    return {"risk_score": score, "risk_category": category, "is_inconclusive": inconclusive, "confidence_level": confidence,
            "score_breakdown": breakdown, "score_math": reconcile(breakdown, score, inconclusive),
            "executive_summary": executive_summary(category, score, findings, chains),
            "summary_explanation": summary, "recommended_actions": actions, "disclaimer": DISCLAIMER}
