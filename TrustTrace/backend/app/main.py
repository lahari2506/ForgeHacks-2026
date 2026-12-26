import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from . import models
from .config import get_settings
from .database import SessionLocal, init_db
from .routes import analyze, health, investigations
from .samples import SAMPLES
from .schemas import AnalyzeRequest
from .services.pipeline import run_investigation

log = logging.getLogger("trusttrace")


def seed_demo() -> None:
    offline = get_settings().model_copy(update={"enable_network_checks": False, "llm_api_key": ""})
    with SessionLocal() as db:
        if db.scalar(select(models.Investigation.id).where(models.Investigation.is_demo).limit(1)):
            return
        for sample in SAMPLES:
            data = {k: v for k, v in sample.items() if k not in ("id", "title")}
            run_investigation(AnalyzeRequest(**{k: v or None for k, v in data.items() if k != "message"},
                                             message=data["message"]), db, offline, is_demo=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if get_settings().seed_demo_data:
        seed_demo()
    yield


app = FastAPI(title="TrustTrace API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins.split(","),
                   allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type"])


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    # Never echo submitted values back: they may contain secrets.
    errors = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "Invalid request", "errors": errors})


@app.exception_handler(Exception)
async def unhandled(_request: Request, exc: Exception):
    log.error("Unhandled %s", type(exc).__name__)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


for module in (health, analyze, investigations):
    app.include_router(module.router)
