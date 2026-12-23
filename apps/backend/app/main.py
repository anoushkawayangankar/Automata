import json
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from app.config import get_settings
from app.ingestion.api import router as ingestion_router
from app.mining.api import router as mining_router
from app.resources import Resources
from app.simulation.api import router as simulation_router

logger = logging.getLogger("automata")
logging.basicConfig(level=logging.INFO, format="%(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.resources = Resources(get_settings())
    yield
    await run_in_threadpool(app.state.resources.close)


app = FastAPI(title="Automata API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=False,
)


@app.middleware("http")
async def request_logging(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request.state.request_id = str(uuid4())
    started = time.monotonic()
    try:
        response = await call_next(request)
    except SQLAlchemyError as exc:
        # Prevent driver exceptions containing row values from reaching ASGI logs.
        response = await unexpected_error(request, exc)
    response.headers["X-Request-ID"] = request.state.request_id
    logger.info(
        json.dumps(
            {
                "event": "http_request",
                "request_id": request.state.request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.monotonic() - started) * 1000, 2),
            }
        )
    )
    return response


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", str(uuid4()))
    logger.error(
        json.dumps(
            {
                "event": "internal_error",
                "request_id": request_id,
                "error_type": type(exc).__name__,
            }
        )
    )
    return JSONResponse(
        status_code=500,
        content={"error": "internal_server_error", "request_id": request_id},
        headers={"X-Request-ID": request_id},
    )


router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": "0.1.0"}


@router.get("/readiness")
def readiness(request: Request) -> JSONResponse:
    checks = {}
    for name, probe in [
        ("database", request.app.state.resources.database_ping),
        ("redis", request.app.state.resources.redis_ping),
    ]:
        try:
            checks[name] = bool(probe())
        except Exception:  # noqa: BLE001 - readiness must fail closed for dependency errors
            checks[name] = False
    ready = all(checks.values())
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"status": "ready" if ready else "unavailable", "checks": checks},
    )


app.include_router(router)
app.include_router(simulation_router)
app.include_router(ingestion_router)
app.include_router(mining_router)
