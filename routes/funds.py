"""Fund routes."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from motor.motor_asyncio import AsyncIOMotorDatabase

from middleware.auth import verify_token


router = APIRouter(tags=["funds"], dependencies=[Depends(verify_token)])


def envelope(data: dict, regime: str = "UNKNOWN") -> dict:
    return {
        "success": True,
        "data": data,
        "generated_at": datetime.utcnow().isoformat(),
        "market_regime": regime,
        "disclaimer": "For informational purposes only. Not SEBI-registered investment advice.",
    }


@router.get("/fund/{amfi_code}")
async def get_fund(amfi_code: str, request: Request) -> dict:
    db: AsyncIOMotorDatabase = request.app.state.db
    analysis = await db.analysis_results.find_one({"amfi_code": amfi_code}, sort=[("timestamp", -1)])
    if not analysis:
        raise HTTPException(status_code=404, detail="Fund analysis not found")
    return envelope(jsonable_encoder(analysis), analysis.get("signals", {}).get("market_regime", "UNKNOWN"))


@router.get("/compare")
async def compare_funds(codes: str = Query(...), request: Request = None) -> dict:
    code_list = [c.strip() for c in codes.split(",") if c.strip()][:5]
    db: AsyncIOMotorDatabase = request.app.state.db
    items = []
    for code in code_list:
        doc = await db.analysis_results.find_one({"amfi_code": code}, sort=[("timestamp", -1)])
        if doc:
            items.append(jsonable_encoder(doc))
    return envelope({"comparison": items})


@router.post("/analyze")
async def analyze_on_demand(payload: dict, request: Request) -> dict:
    return envelope({"queued": True, "request": payload})
