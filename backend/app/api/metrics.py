from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import require_role
from app.database.db import get_session
from app.database.models import AgentStatus
from app.services.metrics_service import metrics_service

router = APIRouter()


class AgentReport(BaseModel):
    agent_id: str
    host_name: str
    cpu_pct: float
    memory_pct: float
    disk_pct: float
    net_sent_kbps: float
    net_recv_kbps: float


@router.get("/latest", dependencies=[Depends(require_role("admin", "viewer"))])
async def latest(session: AsyncSession = Depends(get_session)):
    return await metrics_service.latest_by_host(session)


@router.get("/series/{host_id}", dependencies=[Depends(require_role("admin", "viewer"))])
async def series(host_id: int, window_seconds: int = 600, session: AsyncSession = Depends(get_session)):
    return await metrics_service.series(session, host_id, window_seconds)


@router.post("/agent-report")
async def agent_report(payload: AgentReport, session: AsyncSession = Depends(get_session)):
    row = (await session.execute(select(AgentStatus).where(AgentStatus.agent_id == payload.agent_id))).scalar_one_or_none()
    if not row:
        row = AgentStatus(agent_id=payload.agent_id, host_name=payload.host_name)
        session.add(row)

    row.host_name = payload.host_name
    row.cpu_pct = payload.cpu_pct
    row.memory_pct = payload.memory_pct
    row.disk_pct = payload.disk_pct
    row.net_sent_kbps = payload.net_sent_kbps
    row.net_recv_kbps = payload.net_recv_kbps
    row.last_seen = datetime.utcnow()
    await session.commit()
    return {"status": "ok"}


@router.get("/agents", dependencies=[Depends(require_role("admin", "viewer"))])
async def agents(session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(select(AgentStatus).order_by(AgentStatus.host_name))).scalars().all()
    return [
        {
            "agent_id": r.agent_id,
            "host_name": r.host_name,
            "last_seen": r.last_seen.isoformat(),
            "cpu_pct": r.cpu_pct,
            "memory_pct": r.memory_pct,
            "disk_pct": r.disk_pct,
            "net_sent_kbps": r.net_sent_kbps,
            "net_recv_kbps": r.net_recv_kbps,
        }
        for r in rows
    ]
from app.auth.jwt import require_role
