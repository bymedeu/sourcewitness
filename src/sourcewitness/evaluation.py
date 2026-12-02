"""Explicit adjudication scoring; no LLM judge or title matching."""


def score(known: list[str], predicted: list[str], matches: dict[str, str]):
    if len(set(known)) != len(known) or len(set(predicted)) != len(predicted):
        raise ValueError("defect and finding IDs must be unique")
    if set(matches) - set(predicted) or set(matches.values()) - set(known):
        raise ValueError("adjudication references unknown IDs")
    tp = len(set(matches.values()))
    duplicates = len(matches) - tp
    fp = len(predicted) - len(matches)
    fn = len(known) - tp
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / len(known) if known else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else (0 if known else None)
    )
    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "duplicates": duplicates,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "denominator_policy": "one true positive per adjudicated defect; duplicate reports counted separately",
    }
