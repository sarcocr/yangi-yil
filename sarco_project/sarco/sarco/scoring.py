"""Server-side scoring and tree placement. Correct answers never leave the server."""
QUESTIONS_PER_TREE = 10

# Proposed SARCO tiers (SARCO design; to be adjusted once real Archa behavior is verified).
TIERS = [(9, "top"), (7, "upper"), (5, "lower"), (0, "gift_box")]

def score(correct: list[int], given: list[int]) -> int:
    if len(given) != len(correct):
        raise ValueError("wrong number of answers")
    return sum(1 for c, g in zip(correct, given) if c == g)

def tier(points: int) -> str:
    for threshold, name in TIERS:
        if points >= threshold:
            return name
    return "gift_box"

def rank(attempts: list[dict]) -> list[dict]:
    """Sort by score desc, then earliest submission. Adds 'place' (1-based)."""
    ordered = sorted(attempts, key=lambda a: (-a["score"], a["submitted_at"]))
    for i, a in enumerate(ordered, 1):
        a = a  # in place
        a["place"] = i
    # the single best friend (place 1, score >= 9) hangs under the star
    return ordered
