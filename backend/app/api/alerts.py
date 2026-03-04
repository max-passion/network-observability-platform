from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import require_role
from app.database.db import get_session
from app.database.models import EventLog

router = APIRouter()


@router.get("/logs", dependencies=[Depends(require_role("admin", "viewer"))])
async def logs(limit: int = 200, session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(select(EventLog).order_by(EventLog.ts.desc()).limit(limit))).scalars().all()
    return [
        {
            "id": r.id,
            "host_id": r.host_id,
            "level": r.level,
            "event_type": r.event_type,
            "message": r.message,
            "payload": r.payload,
            "ts": r.ts.isoformat(),
        }
        for r in rows
    ]
from app.auth.jwt import require_role
