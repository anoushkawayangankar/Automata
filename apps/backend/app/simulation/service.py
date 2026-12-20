"""Transactional generation and bounded process-local worker management."""

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Engine, insert, select
from sqlalchemy.orm import Session

from app.simulation import models as m
from app.simulation.generator import MODELS, generate, summarize
from app.simulation.schemas import SimulationConfig
from app.simulation.validation import validate

logger = logging.getLogger("automata")
executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="simulation")
capacity = threading.BoundedSemaphore(1)


def execute(engine: Engine, run_id: str, organization_id: str) -> None:
    started = time.perf_counter()
    try:
        with Session(engine) as session:
            run = session.scalar(
                select(m.SimulationRun).where(
                    m.SimulationRun.id == run_id,
                    m.SimulationRun.organization_id == organization_id,
                )
            )
            if run is None:
                return
            run.status, run.progress = m.Status.running, 5
            config = SimulationConfig.model_validate(run.configuration)
            session.commit()
        data = generate(config, organization_id, run_id)
        validation = validate(
            data, datetime.combine(config.end_date, datetime.max.time(), UTC)
        )
        if not validation["valid"]:
            raise ValueError("Generated data failed validation")
        with Session(engine) as session:
            for model in MODELS:
                rows = data[model.__tablename__]
                for offset in range(0, len(rows), 1000):
                    session.execute(insert(model), rows[offset : offset + 1000])
            run = session.get(m.SimulationRun, run_id)
            assert run is not None
            run.summary = summarize(data) | {
                "validation": validation,
                "generation_seconds": round(time.perf_counter() - started, 3),
            }
            run.status, run.progress = m.Status.completed, 100
            session.commit()
    except Exception as exc:  # noqa: BLE001 - worker records failure without leaking DB details
        logger.error(
            "simulation_failed run_id=%s error_type=%s", run_id, type(exc).__name__
        )
        with Session(engine) as session:
            run = session.get(m.SimulationRun, run_id)
            if run is not None:
                run.status, run.error = (
                    m.Status.failed,
                    "Generation failed; inspect server logs by run ID",
                )
                session.commit()
    finally:
        capacity.release()


def serialize(row: Any) -> dict[str, Any]:
    from sqlalchemy.inspection import inspect

    return {
        column.key: getattr(row, column.key) for column in inspect(type(row)).columns
    }
