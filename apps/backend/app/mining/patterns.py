from collections import Counter
from typing import Any


def contiguous(
    cases: dict[str, list[dict[str, Any]]], minimum_support: float, max_length: int
) -> list[dict[str, Any]]:
    counts: Counter[tuple[str, ...]] = Counter()
    for trace in cases.values():
        sequence = tuple(r["activity"] for r in trace)
        seen = {
            sequence[i : i + length]
            for length in range(2, max_length + 1)
            for i in range(max(0, len(sequence) - length + 1))
        }
        counts.update(seen)
    return [
        {
            "sequence": list(pattern),
            "affected_cases": count,
            "support": count / len(cases),
            "kind": "contiguous",
        }
        for pattern, count in sorted(
            counts.items(), key=lambda item: (-item[1], -len(item[0]), item[0])
        )
        if cases and count / len(cases) >= minimum_support
    ]
