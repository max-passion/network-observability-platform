from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import require_role
from app.database.db import get_session
from app.database.models import Host
from app.services.runtime import monitor_manager

router = APIRouter()


class HostCreate(BaseModel):
    name: str
    address: str
    interval_seconds: int = 1
    packet_loss_threshold: float = 20.0
    latency_threshold_ms: float = 200.0
    check_http_url: str | None = None
    check_dns_name: str | None = None


class HostUpdate(BaseModel):
    interval_seconds: int | None = None
    packet_loss_threshold: float | None = None
    latency_threshold_ms: float | None = None
    check_http_url: str | None = None
    check_dns_name: str | None = None
    is_active: bool | None = None


@router.get("", dependencies=[Depends(require_role("admin", "viewer"))])
async def list_hosts(session: AsyncSession = Depends(get_session)):
    rows = (await session.execute(select(Host).order_by(Host.id))).scalars().all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "address": r.address,
            "interval_seconds": r.interval_seconds,
            "packet_loss_threshold": r.packet_loss_threshold,
            "latency_threshold_ms": r.latency_threshold_ms,
            "check_http_url": r.check_http_url,
            "check_dns_name": r.check_dns_name,
            "is_active": r.is_active,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("", dependencies=[Depends(require_role("admin"))])
async def create_host(payload: HostCreate, session: AsyncSession = Depends(get_session)):
    host = Host(**payload.model_dump())
    session.add(host)
    await session.commit()
    await session.refresh(host)
    await monitor_manager.reload_hosts()
    return {"id": host.id}


@router.patch("/{host_id}", dependencies=[Depends(require_role("admin"))])
async def update_host(host_id: int, payload: HostUpdate, session: AsyncSession = Depends(get_session)):
    host = (await session.execute(select(Host).where(Host.id == host_id))).scalar_one_or_none()
    if not host:
        raise HTTPException(status_code=404, detail="Host not found")
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(host, k, v)
    await session.commit()
    await monitor_manager.reload_hosts()
    return {"status": "updated"}


@router.delete("/{host_id}", dependencies=[Depends(require_role("admin"))])
async def delete_host(host_id: int, session: AsyncSession = Depends(get_session)):
    host = (await session.execute(select(Host).where(Host.id == host_id))).scalar_one_or_none()
    if not host:
        raise HTTPException(status_code=404, detail="Host not found")
    await session.delete(host)
    await session.commit()
    await monitor_manager.reload_hosts()
    return {"status": "deleted"}
