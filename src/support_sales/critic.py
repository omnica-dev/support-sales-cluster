"""Claims Critic: checks every outbound draft before a human can approve it.

Blocks: unsupported claims, prices that deviate from config, compliance /
certification language, invented traction/testimonials, pressure tactics.
A blocked draft cannot be approved; it must be edited and re-checked.
"""
import re

FORBIDDEN = [
    ("certified", "certification claim"),
    ("fully compliant", "compliance claim"),
    ("hipaa compliant", "compliance claim"),
    ("guaranteed results", "guaranteed-results claim"),
    ("guarantee", "guarantee claim"),
    ("#1", "ranking claim"),
    ("best in the", "superlative claim"),
    ("thousands of customers", "invented traction"),
    ("our clients love", "invented testimonial"),
    ("customers love", "invented testimonial"),
    ("act now", "pressure tactic"),
    ("limited time", "pressure tactic"),
    ("offer expires", "pressure tactic"),
    ("only today", "pressure tactic"),
    ("don't miss out", "pressure tactic"),
]
NEGATIONS = ("not ", "no ", "never ", "does not ", "do not ", "isn't ", "is not ")


def _negated(text: str, idx: int) -> bool:
    window = text[max(0, idx - 40):idx]
    return any(n in window for n in NEGATIONS)


def check_draft(text: str, allowed_prices) -> dict:
    """Return {'ok': bool, 'reasons': [str]} for an outbound draft."""
    reasons = []
    low = text.lower()
    for phrase, label in FORBIDDEN:
        start = 0
        while True:
            idx = low.find(phrase, start)
            if idx == -1:
                break
            if not _negated(low, idx):
                reasons.append(f"Blocked {label}: '{phrase}' is not supported by the knowledge base.")
                break
            start = idx + len(phrase)
    allowed = {int(p) for p in allowed_prices}
    for m in re.finditer(r"\$\s?(\d[\d,]*)", text):
        amount = int(m.group(1).replace(",", ""))
        if amount not in allowed:
            reasons.append(
                f"Blocked price deviation: ${amount} is not in the published pricing config."
            )
    return {"ok": not reasons, "reasons": reasons}
