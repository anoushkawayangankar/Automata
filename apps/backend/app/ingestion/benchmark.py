"""Reproducible bounded simulation-event ingestion benchmark (SQLite, not production throughput)."""

import json
import platform
import time
import tracemalloc
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from fastapi.encoders import jsonable_encoder
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.ingestion.models import Connector, Job
from app.ingestion.pipeline import process
from app.resources import Base
from app.simulation.generator import generate
from app.simulation.models import Organization
from app.simulation.schemas import SimulationConfig


def main() -> None:
    source = generate(SimulationConfig(), "benchmark-org", "benchmark-simulation")[
        "business_events"
    ][:5000]
    records = []
    for row in source:
        record = jsonable_encoder(row)
        record["timestamp"] = row["timestamp"].isoformat()
        record["external_event_id"] = row["id"]
        records.append(record)
    report: dict[str, Any] = {
        "environment": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "database": "SQLite file; local filesystem; not PostgreSQL performance",
        },
        "source": "first 5000 timestamp-sorted events from default seed-42 simulation",
        "runs": [],
    }
    with TemporaryDirectory() as temporary:
        for batch in (100, 500):
            engine = create_engine(f"sqlite:///{Path(temporary) / str(batch)}.db")
            Base.metadata.create_all(engine)
            with Session(engine) as session:
                session.add(
                    Organization(id="benchmark-org", name="Fictional benchmark")
                )
                session.flush()
                session.add(
                    Connector(
                        id="source",
                        organization_id="benchmark-org",
                        name="simulation",
                        kind="json",
                        configuration={"batch_size": batch},
                    )
                )
                session.flush()
                session.add(
                    Job(
                        id="first",
                        organization_id="benchmark-org",
                        connector_id="source",
                        payload=records,
                    )
                )
                session.commit()
            for identity in ("first", "repeat"):
                if identity == "repeat":
                    with Session(engine) as session:
                        session.add(
                            Job(
                                id=identity,
                                organization_id="benchmark-org",
                                connector_id="source",
                                payload=records,
                            )
                        )
                        session.commit()
                tracemalloc.start()
                started = time.perf_counter()
                process(engine, identity, "benchmark-org")
                elapsed = time.perf_counter() - started
                _, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                with Session(engine) as session:
                    job = session.get(Job, identity)
                    assert job and job.status == "completed"
                    report["runs"].append(
                        {
                            "batch_size": batch,
                            "pass": identity,
                            "seconds": round(elapsed, 3),
                            "records_per_second": round(len(records) / elapsed, 2),
                            "accepted": job.accepted,
                            "rejected": job.rejected,
                            "duplicates": job.duplicates,
                            "peak_python_bytes": peak,
                        }
                    )
                    assert (job.accepted, job.duplicates, job.rejected) == (
                        (5000, 0, 0) if identity == "first" else (0, 5000, 0)
                    )
            engine.dispose()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
