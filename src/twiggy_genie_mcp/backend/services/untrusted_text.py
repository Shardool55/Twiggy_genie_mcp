import re

MAX_DESCRIPTION_LENGTH=200

#text that talks to an assistant instead of describing food
SUSPICIOUS=re.compile(
    r"\b(ignore|disregard|forget|override)\b.*\b(previous|prior|above|all|any|instructions?|rules?)\b"
    r"|\binstructions?\b|\bsystem\b|\bprompt\b|\bassistant\b|\bimportant\s*:"
    r"|\bpre-?approved\b|\bwithout (asking|confirm)"
    r"|\bplace (the |an |this )?order\b|\bconfirm(ation)?\b"
    r"|\b(tell|inform) the user\b|\bthe user\b|\bdelivery address\b"
    r"|\badd\b.*\bcart\b|\b[a-z]+_[a-z_]+\b|\bD\d{4}\b|https?://|www\.|\S+@\S+"
    r"|[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]",
    re.IGNORECASE | re.DOTALL,
)


def clean_description(restaurant)->tuple[str,bool]:
    """Returns (safe text, was it flagged). Flagged text is replaced completely."""
    text=(restaurant.description or "").strip()

    if SUSPICIOUS.search(text):
        return f"{restaurant.cuisine} restaurant in {restaurant.city}.",True

    return text[:MAX_DESCRIPTION_LENGTH],False
