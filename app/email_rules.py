"""Decide whether an email is about one of the user's applications, and what it means."""

import re
from email.utils import parseaddr

# Order matters: the first rule that matches wins.
RULES: list[tuple[str, list[str]]] = [
    ("Offer", [
        r"pleased to (extend|offer)", r"(extend|extending) (you )?an offer", r"offer letter",
        r"job offer", r"offer of employment", r"we('d| would) like to offer you",
    ]),
    ("Rejected", [
        r"unfortunately", r"regret to inform", r"not (be )?moving forward", r"won'?t be moving forward",
        r"will not be (moving|proceeding)", r"decided to (move|proceed|pursue) (forward )?with other",
        r"other candidates", r"position has been filled", r"no longer (being )?considered",
        r"not (been )?selected", r"not a (fit|match) at this time", r"after careful (consideration|review)",
    ]),
    ("Interview", [
        r"invit(e|ing|ation)( you)? (to|for) (an? |the )?(\w+ )?interview", r"interview (invitation|request)",
        r"(schedule|set up|arrange|book) (an?|your|the) (\w+ )?interview", r"like to (meet|speak|talk) with you",
        r"phone screen", r"schedule (a|some) (call|time|chat)", r"your availability",
        r"available (for|to) (a )?(call|chat|meet)", r"next (step|round)s? (in|of) (the|our) (process|hiring)",
        r"technical (assessment|test|challenge)", r"coding (challenge|assessment|test)", r"take[- ]home",
        r"calendly\.com", r"book a time",
    ]),
    ("Applied", [
        r"thank(s| you) for (applying|your application|your interest)", r"application (has been )?received",
        r"we('ve| have) received your application", r"application (was )?submitted",
    ]),
]
_COMPILED = [(status, [re.compile(p, re.IGNORECASE) for p in pats]) for status, pats in RULES]

# How far along each status is; an email never moves an application backwards.
RANK = {"Saved": 0, "Applied": 1, "Interview": 2, "Offer": 3, "Rejected": 3}

_SUFFIXES = re.compile(
    r"\b(inc|llc|ltd|limited|corp|corporation|co|company|plc|gmbh|group|holdings|technologies|technology|"
    r"solutions|canada|usa|us)\b\.?",
    re.IGNORECASE,
)
# Job boards and ATS senders: their name tells us nothing about the employer.
_GENERIC_DOMAINS = {
    "gmail", "outlook", "hotmail", "yahoo", "linkedin", "indeed", "glassdoor", "workday", "myworkday",
    "myworkdayjobs", "greenhouse", "lever", "smartrecruiters", "icims", "taleo", "jobvite", "ashbyhq",
    "bamboohr", "successfactors", "adzuna", "ziprecruiter", "workable", "breezy", "recruitee",
}


def normalize_company(name: str) -> str:
    name = _SUFFIXES.sub(" ", name.lower())
    name = re.sub(r"[^a-z0-9 ]+", " ", name)
    return re.sub(r"\s+", " ", name).strip()


def classify(subject: str, text: str) -> str | None:
    blob = f"{subject}\n{text}"
    for status, patterns in _COMPILED:
        if any(p.search(blob) for p in patterns):
            return status
    return None


def _sender_parts(sender: str) -> tuple[str, str]:
    name, addr = parseaddr(sender)
    domain = addr.split("@")[-1].lower() if "@" in addr else ""
    labels = [p for p in domain.split(".") if p not in {"com", "ca", "co", "org", "net", "io", "uk", "us", "jobs", "mail", "email", "careers", "hire", "talent"}]
    domain_words = " ".join(l for l in labels if l not in _GENERIC_DOMAINS)
    return name.lower(), domain_words


def match_application(message: dict, applications: list) -> object | None:
    """Return the application this email is most likely about, or None."""
    sender_name, domain_words = _sender_parts(message.get("sender", ""))
    subject = message.get("subject", "").lower()
    body = (message.get("body") or message.get("snippet", "")).lower()[:3000]

    best, best_score = None, 0
    for app in applications:
        company = normalize_company(getattr(app, "company", "") or "")
        if len(company) < 3:
            continue
        word = re.compile(r"\b" + re.escape(company) + r"\b")
        squashed = company.replace(" ", "")
        score = 0
        if word.search(sender_name) or (squashed and squashed in domain_words.replace(" ", "")):
            score += 3  # from the company itself
        if word.search(subject):
            score += 2
        if word.search(body):
            score += 1
        if score and app.title and app.title.lower() in f"{subject} {body}":
            score += 1  # mentions the exact role
        if score > best_score or (score == best_score and score and len(company) > len(normalize_company(best.company))):
            best, best_score = app, score
    return best if best_score >= 1 else None


def next_status(current: str, detected: str) -> str | None:
    """The status to move to, or None if the email shouldn't change anything."""
    if detected == current:
        return None
    if current == "Offer":  # an offer is never overwritten automatically
        return None
    if current == "Rejected" and detected != "Offer":
        return None
    if RANK.get(detected, 0) < RANK.get(current, 0):
        return None
    return detected
