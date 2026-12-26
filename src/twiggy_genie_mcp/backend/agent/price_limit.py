import re

LIMIT=re.compile(
    r"\b(?:under|below|within|less than|up ?to|max(?:imum)?|at most|(?:no|not) more than|limit (?:is|to|of))"
    r"\s*(?:₹|rs\.?|inr)?\s*(\d[\d,]*)(?![\d,])"
    #"under 30 minutes" is not a price
    r"(?!\s*(?:min|hour|hr|km|cal|star|people|%))",
    re.IGNORECASE,
)
NO_LIMIT=re.compile(r"\b(?:any price|no (?:price )?limit|price (?:doesn't|does not) matter)\b",re.IGNORECASE)


def price_limit(messages:list[dict])->int | None:
    """The newest price limit the user typed since their last order."""
    limit=None

    for message in messages:
        text=message.get("content") or ""

        if message["role"]=="assistant" and text.startswith("Order placed!"):
            limit=None
        elif message["role"]=="user":
            if NO_LIMIT.search(text):
                limit=None
            for amount in LIMIT.findall(text):
                limit=int(amount.replace(",",""))

    return limit
