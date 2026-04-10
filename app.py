"""FastAPI gateway app for MF intelligence."""
from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorClient
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from middleware.rate_limit import limiter
from routes.funds import router as funds_router
from routes.recommendations import router as recommendations_router
from routes.signals import router as signals_router


app = FastAPI(title="MF Intelligence API")
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)

origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup() -> None:
    client = AsyncIOMotorClient(os.environ["MONGODB_URI"])
    app.state.mongo = client
    app.state.db = client["mf_intelligence"]


@app.on_event("shutdown")
async def shutdown() -> None:
    app.state.mongo.close()


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(status_code=429, content={"success": False, "error": "rate_limit_exceeded"})


@app.get("/health")
async def health() -> dict:
    return {"success": True, "data": {"status": "ok"}, "generated_at": "", "market_regime": "N/A", "disclaimer": "For informational purposes only. Not SEBI-registered investment advice."}


@app.middleware("http")
async def cache_control(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/recommendations"):
        response.headers["Cache-Control"] = "max-age=3600"
    return response


app.include_router(recommendations_router)
app.include_router(funds_router)
app.include_router(signals_router)
