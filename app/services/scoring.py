WEIGHTS = {
    "relevance": 30,
    "technical": 30,
    "clarity": 20,
    "completeness": 10,
    "reasoning": 10,
}


def clamp_score(value: object) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return 0.0
    return round(max(0.0, min(100.0, score)), 1)


def weighted_score(scores: dict[str, float]) -> float:
    total = sum(clamp_score(scores.get(name, 0)) * weight for name, weight in WEIGHTS.items())
    return round(total / 100, 1)
