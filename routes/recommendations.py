"""Recommendation routes."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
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
    return envelope(report or {}, report.get("generated_at") if report else None, (report or {}).get("market_regime", "UNKNOWN"))


@router.get("/top-pick")
async def top_pick(request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    report = await db.recommendations.find_one(sort=[("generated_at", -1)])
    return envelope((report or {}).get("top_pick", {}), (report or {}).get("generated_at"), (report or {}).get("market_regime", "UNKNOWN"))


@router.get("/{category}")
async def category_report(category: str, request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    report = await db.recommendations.find_one(sort=[("generated_at", -1)])
    data = ((report or {}).get("by_category") or {}).get(category, [])
    return envelope({"category": category, "funds": data}, (report or {}).get("generated_at"), (report or {}).get("market_regime", "UNKNOWN"))
