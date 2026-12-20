"""Run the default deterministic dataset and emit measured validation evidence."""

import json
import time
from datetime import UTC, datetime

from app.simulation.generator import generate, summarize
from app.simulation.schemas import SimulationConfig
from app.simulation.validation import validate


def main() -> None:
    config = SimulationConfig()
    started = time.perf_counter()
    data = generate(config, "00000000-0000-0000-0000-000000000001", "benchmark-seed-42")
    elapsed = time.perf_counter() - started
    report = {
        "configuration": config.model_dump(mode="json"),
        **summarize(data),
        "organization_count": 1,
        "generation_seconds": round(elapsed, 3),
        "validation": validate(
            data, datetime.combine(config.end_date, datetime.max.time(), UTC)
        ),
    }
    print(json.dumps(report, indent=2))
    if not report["validation"]["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
