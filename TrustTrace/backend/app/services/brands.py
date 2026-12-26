"""Curated brand -> official domain dictionary plus domain/lookalike helpers. Not exhaustive."""
BRANDS: dict[str, set[str]] = {
    "google": {"google.com"}, "microsoft": {"microsoft.com"}, "amazon": {"amazon.com", "amazon.in", "amazon.jobs"},
    "infosys": {"infosys.com"}, "tcs": {"tcs.com"}, "wipro": {"wipro.com"}, "accenture": {"accenture.com"},
    "flipkart": {"flipkart.com", "flipkartcareers.com"}, "deloitte": {"deloitte.com"}, "ibm": {"ibm.com"},
    "oracle": {"oracle.com"}, "adobe": {"adobe.com"}, "meta": {"meta.com", "fb.com", "metacareers.com"},
    "apple": {"apple.com"}, "netflix": {"netflix.com"}, "cognizant": {"cognizant.com"},
    "capgemini": {"capgemini.com"}, "hcltech": {"hcltech.com", "hcl.com"}, "zoho": {"zoho.com", "zohocorp.com"},
    "paytm": {"paytm.com"}, "swiggy": {"swiggy.com", "swiggy.in"}, "zomato": {"zomato.com"},
    "razorpay": {"razorpay.com"}, "intel": {"intel.com"}, "nvidia": {"nvidia.com"}, "samsung": {"samsung.com"},
    "salesforce": {"salesforce.com"}, "linkedin": {"linkedin.com"}, "uber": {"uber.com"},
    "atlassian": {"atlassian.com"}, "cisco": {"cisco.com"},
}
ALIASES = {"tata consultancy services": "tcs", "hcl": "hcltech", "facebook": "meta", "amazon web services": "amazon"}
FREE_WEBMAIL = {"gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "outlook.com", "hotmail.com", "live.com",
                "rediffmail.com", "protonmail.com", "proton.me", "icloud.com", "aol.com"}
ATS_DOMAINS = {"greenhouse.io", "lever.co", "myworkdayjobs.com", "workday.com", "smartrecruiters.com",
               "ashbyhq.com", "linkedin.com", "internshala.com", "unstop.com", "naukri.com"}
_SECOND_LEVEL = {"co", "com", "org", "net", "ac", "edu", "gov"}
_HOMOGLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "|": "l"})


def registrable_domain(host: str) -> str:
    labels = host.lower().strip(".").split(".")
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in _SECOND_LEVEL:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def brand_key(company: str | None) -> str | None:
    if not company:
        return None
    name = " ".join(company.lower().replace(",", " ").split())
    for alias, key in ALIASES.items():
        if name == alias or name.startswith(alias + " "):
            return key
    first = name.split()[0].strip(".")
    return first if first in BRANDS else None


def levenshtein(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _skeleton(label: str) -> str:
    return label.translate(_HOMOGLYPHS).replace("rn", "m").replace("vv", "w")


def find_lookalike(host: str, company: str | None = None, official: str | None = None) -> str | None:
    """Return a description if host imitates a known or claimed brand, else None."""
    reg = registrable_domain(host)
    all_official = set().union(*BRANDS.values()) | ({official} if official else set())
    if reg in all_official or reg in FREE_WEBMAIL or reg in ATS_DOMAINS:
        return None
    targets = set(BRANDS)
    if company:
        compact = "".join(c for c in company.lower().split()[0] if c.isalnum())
        if len(compact) >= 4:
            targets.add(compact)
    if official:
        targets.add(official.split(".")[0])
    sld = reg.split(".")[0]
    tokens = [t for label in host.lower().split(".")[:-1] for t in label.split("-")]
    for brand in sorted(targets):
        if sld == brand:
            # Same name under another suffix is only suspicious if we know the real domain.
            if brand in BRANDS or official:
                return f"'{reg}' uses the name '{brand}' on a domain that is not its listed official domain"
            continue
        if brand in tokens:
            return f"'{host}' embeds the brand '{brand}' in an unofficial domain"
        if any(t != brand and _skeleton(t) == brand for t in tokens):
            return f"'{host}' uses look-alike characters imitating '{brand}'"
        if len(brand) >= 5 and levenshtein(sld, brand) == 1:
            return f"'{sld}' differs from '{brand}' by one character"
    return None
