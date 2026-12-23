import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.mining.engine import execute
from app.mining.models import Analysis, ModelVersion
from app.mining.schemas import AnalysisConfig, Page, RunView
from app.simulation.api import Tenant
from app.simulation.models import Organization
from app.simulation.service import serialize

router = APIRouter(prefix="/api/v1/mining", tags=["process-intelligence"])
worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="process-mining")


def find(session: Session, identity: str, organization: str) -> Analysis:
    run = session.scalar(
        select(Analysis).where(
            Analysis.id == identity, Analysis.organization_id == organization
        )
    )
    if run is None:
        raise HTTPException(404, "Analysis not found")
    return run


def view(run: Analysis) -> dict[str, Any]:
    return {key: value for key, value in serialize(run).items() if key != "results"}


@router.post("/analyses", response_model=RunView, status_code=202)
def create(config: AnalysisConfig, request: Request, organization: Tenant) -> RunView:
    with Session(request.app.state.resources.engine, expire_on_commit=False) as session:
        org = session.scalar(
            select(Organization)
            .where(Organization.id == organization)
            .with_for_update()
        )
        if org is None:
            raise HTTPException(422, "Ingest canonical events before analysis")
        active = (
            session.scalar(
                select(func.count())
                .select_from(Analysis)
                .where(
                    Analysis.organization_id == organization,
                    Analysis.status.in_(["pending", "running"]),
                )
            )
            or 0
        )
        if active:
            raise HTTPException(409, "One active process analysis per organization")
        if (
            config.reference_model_id
            and session.scalar(
                select(ModelVersion.id).where(
                    ModelVersion.id == config.reference_model_id,
                    ModelVersion.organization_id == organization,
                )
            )
            is None
        ):
            raise HTTPException(404, "Reference model not found")
        run = Analysis(
            id=str(uuid4()),
            organization_id=organization,
            configuration=config.model_dump(mode="json"),
        )
        session.add(run)
        session.commit()
        worker.submit(execute, request.app.state.resources.engine, run.id, organization)
        return RunView(data=view(run))


@router.get("/analyses", response_model=Page)
def history(
    request: Request,
    organization: Tenant,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> Page:
    with Session(request.app.state.resources.engine) as session:
        rows = session.scalars(
            select(Analysis)
            .where(Analysis.organization_id == organization)
            .order_by(Analysis.created_at.desc(), Analysis.id)
            .limit(limit)
            .offset(offset)
        ).all()
        total = (
            session.scalar(
                select(func.count())
                .select_from(Analysis)
                .where(Analysis.organization_id == organization)
            )
            or 0
        )
        return Page(
            items=[view(row) for row in rows], total=total, limit=limit, offset=offset
        )


@router.get("/analyses/{identity}", response_model=RunView)
def status(identity: str, request: Request, organization: Tenant) -> RunView:
    with Session(request.app.state.resources.engine) as session:
        run = find(session, identity, organization)
        summary = {
            key: run.results[key]
            for key in [
                "quality",
                "training_cases",
                "heldout_cases",
                "dfg_matches_pm4py",
                "timings",
                "total_seconds",
            ]
            if key in run.results
        }
        models = session.scalars(
            select(ModelVersion).where(
                ModelVersion.analysis_id == identity,
                ModelVersion.organization_id == organization,
            )
        ).all()
        return RunView(
            data=view(run)
            | {
                "summary": summary,
                "models": [{"id": m.id, "version": m.version} for m in models],
            }
        )


@router.get("/analyses/{identity}/model", response_model=RunView)
def model(identity: str, request: Request, organization: Tenant) -> RunView:
    with Session(request.app.state.resources.engine) as session:
        run = find(session, identity, organization)
        saved = session.scalar(
            select(ModelVersion).where(
                ModelVersion.analysis_id == run.id,
                ModelVersion.organization_id == organization,
            )
        )
        if saved is None:
            raise HTTPException(409, "Model not ready")
        return RunView(
            data={
                "id": saved.id,
                "version": saved.version,
                "representation": saved.representation,
            }
        )


@router.get("/analyses/{identity}/variants/{variant_id}/cases", response_model=Page)
def variant_cases(
    identity: str,
    variant_id: str,
    request: Request,
    organization: Tenant,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> Page:
    with Session(request.app.state.resources.engine) as session:
        run = find(session, identity, organization)
        variant = next(
            (v for v in run.results.get("variants", []) if v["id"] == variant_id), None
        )
        if variant is None:
            raise HTTPException(404, "Variant not found")
        keys = variant["cases"]
        return Page(
            items=[
                {"case_id": key, "events": run.results["case_events"][key]}
                for key in keys[offset : offset + limit]
            ],
            total=len(keys),
            limit=limit,
            offset=offset,
        )


@router.get("/analyses/{identity}/export")
def export(
    identity: str,
    request: Request,
    organization: Tenant,
    format: Literal["json", "pnml"] = "json",
) -> Response:
    with Session(request.app.state.resources.engine) as session:
        run = find(session, identity, organization)
        if run.status != "completed":
            raise HTTPException(409, "Analysis not completed")
        if format == "json":
            return Response(
                json.dumps(
                    jsonable_encoder(
                        {"configuration": run.configuration, "results": run.results}
                    )
                ),
                media_type="application/json",
                headers={"Content-Disposition": 'attachment; filename="analysis.json"'},
            )
        saved = session.scalar(
            select(ModelVersion).where(
                ModelVersion.analysis_id == identity,
                ModelVersion.organization_id == organization,
            )
        )
        if saved is None:
            raise HTTPException(409, "Model not ready")
        return Response(
            saved.pnml,
            media_type="application/xml",
            headers={"Content-Disposition": 'attachment; filename="model.pnml"'},
        )


@router.post(
    "/analyses/{identity}/conformance", response_model=RunView, status_code=202
)
def compare(
    identity: str, config: AnalysisConfig, request: Request, organization: Tenant
) -> RunView:
    with Session(request.app.state.resources.engine) as session:
        find(session, identity, organization)
        saved = session.scalar(
            select(ModelVersion).where(
                ModelVersion.analysis_id == identity,
                ModelVersion.organization_id == organization,
            )
        )
        if saved is None:
            raise HTTPException(409, "Reference model not ready")
        config = config.model_copy(update={"reference_model_id": saved.id})
    return create(config, request, organization)


@router.get("/analyses/{identity}/{section}", response_model=RunView)
def section(
    identity: str,
    section: Literal[
        "graph",
        "variants",
        "performance",
        "bottlenecks",
        "conformance",
        "patterns",
        "opportunities",
    ],
    request: Request,
    organization: Tenant,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    activity: str | None = Query(None, max_length=200),
    min_frequency: int = Query(1, ge=1),
    rare: bool = False,
    min_probability: float = Query(0, ge=0, le=1),
) -> RunView:
    with Session(request.app.state.resources.engine) as session:
        run = find(session, identity, organization)
        if run.status != "completed":
            raise HTTPException(409, "Analysis not completed")
        value = (
            run.results["performance"]["bottlenecks"]
            if section == "bottlenecks"
            else run.results[section]
        )
        if section == "graph":
            value = dict(
                value,
                edges=[
                    edge
                    for edge in value["edges"]
                    if edge["frequency"] >= min_frequency
                    and edge["probability"] >= min_probability
                ],
            )
        if isinstance(value, list):
            if section == "variants":
                value = [
                    row
                    for row in value
                    if row["frequency"] >= min_frequency
                    and (not rare or row["frequency"] == 1)
                    and (not activity or activity in row["sequence"])
                ]
            elif section == "opportunities" and activity:
                value = [row for row in value if row["activity"] == activity]
            total = len(value)
            value = {
                "items": [
                    {k: v for k, v in row.items() if k != "cases"}
                    for row in value[offset : offset + limit]
                ],
                "total": total,
                "limit": limit,
                "offset": offset,
            }
        return RunView(data=value)


@router.get(
    "/analyses/{identity}/variants/{left}/compare/{right}", response_model=RunView
)
def compare_variants(
    identity: str, left: str, right: str, request: Request, organization: Tenant
) -> RunView:
    with Session(request.app.state.resources.engine) as session:
        run = find(session, identity, organization)
        paths = {v["id"]: v for v in run.results.get("variants", [])}
        if left not in paths or right not in paths:
            raise HTTPException(404, "Variant not found")
        a, b = paths[left], paths[right]
        return RunView(
            data={
                "left": {k: v for k, v in a.items() if k != "cases"},
                "right": {k: v for k, v in b.items() if k != "cases"},
                "mean_duration_delta_seconds": b["duration_seconds"]["mean"]
                - a["duration_seconds"]["mean"],
                "frequency_delta": b["frequency"] - a["frequency"],
            }
        )
