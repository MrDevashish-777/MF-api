"""Authentication middleware/dependency."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status

import os


def verify_token(authorization: str | None = Header(default=None)) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    token = authorization.replace("Bearer ", "", 1).strip()
    if token != os.getenv("API_SECRET_TOKEN", ""):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return True


AuthDependency = Depends(verify_token)
