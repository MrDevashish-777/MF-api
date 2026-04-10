"""Signals and market context routes."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
from motor.motor_asyncio import AsyncIOMotorDatabase

from middleware.auth import verify_token


router = APIRouter(tags=["signals"], dependencies=[Depends(verify_token)])


def envelope(data: dict, regime: str = "UNKNOWN") -> dict:
    return {
        "success": True,
        "data": data,
        "generated_at": datetime.utcnow().isoformat(),
        "market_regime": regime,
        "disclaimer": "For informational purposes only. Not SEBI-registered investment advice.",
    }


@router.get("/signals")
async def get_signals(request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    report = await db.recommendations.find_one(sort=[("generated_at", -1)])
    data = {"market_regime": (report or {}).get("market_regime"), "investment_mode": ((report or {}).get("top_pick") or {}).get("investment_mode")}
    return envelope(data, data.get("market_regime", "UNKNOWN"))


@router.get("/market-context")
async def market_context(request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    report = await db.recommendations.find_one(sort=[("generated_at", -1)])
    top = (report or {}).get("top_pick", {})
    data = {
        "pe": (report or {}).get("market_context", {}).get("nifty_pe"),
        "vix": (report or {}).get("market_context", {}).get("india_vix"),
        "regime": (report or {}).get("market_regime"),
        "entry_timing": top.get("signals", {}).get("entry_timing"),
    }
    return envelope(data, data.get("regime", "UNKNOWN"))
