"""Recommendation routes."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.encoders import jsonable_encoder
from motor.motor_asyncio import AsyncIOMotorDatabase

from middleware.auth import verify_token


router = APIRouter(prefix="/recommendations", tags=["recommendations"], dependencies=[Depends(verify_token)])


def envelope(data: dict, generated_at: datetime | None = None, regime: str = "UNKNOWN") -> dict:
    return {
        "success": True,
        "data": data,
        "generated_at": (generated_at or datetime.utcnow()).isoformat(),
        "market_regime": regime,
        "disclaimer": "For informational purposes only. Not SEBI-registered investment advice.",
    }


@router.get("")
async def latest_report(request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    report = await db.recommendations.find_one(sort=[("generated_at", -1)])
    safe = jsonable_encoder(report or {})
    return envelope(safe, report.get("generated_at") if report else None, (report or {}).get("market_regime", "UNKNOWN"))


@router.get("/top-pick")
async def top_pick(request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    report = await db.recommendations.find_one(sort=[("generated_at", -1)])
    top = jsonable_encoder((report or {}).get("top_pick") or {})
    return envelope(top, (report or {}).get("generated_at"), (report or {}).get("market_regime", "UNKNOWN"))


@router.get("/{category}")
async def category_report(category: str, request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    report = await db.recommendations.find_one(sort=[("generated_at", -1)])
    data = jsonable_encoder(((report or {}).get("by_category") or {}).get(category, []))
    return envelope({"category": category, "funds": data}, (report or {}).get("generated_at"), (report or {}).get("market_regime", "UNKNOWN"))
