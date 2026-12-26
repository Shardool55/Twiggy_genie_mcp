import re

YES=(
    r"yes|yeah|yep|yup|ya|haan|haa|han|ji|हाँ|हां|ok|okay|sure|confirm|confirmed"
    r"|go ahead|go for it|do it|place it|place (?:the|my) order|order it"
)
POLITE=r"please|pls|thanks|thank you|great|perfect|sounds good"

ONLY_YES=re.compile(
    rf"(?=.*(?<!\w)(?:{YES})(?:[\s,.!]|$))(?:(?:{YES}|{POLITE})(?:[\s,.!]+|$))+",
    re.IGNORECASE,
)


def is_yes(text:str)->bool:
    """True only when the whole message agrees. "yes but make it two" is a change, not a yes."""
    return ONLY_YES.fullmatch(text.strip()) is not None
