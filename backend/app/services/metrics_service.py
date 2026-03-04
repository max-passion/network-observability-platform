from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import MetricPoint


class MetricsService:
    @staticmethod
    def _ts_utc_z(dt: datetime) -> str:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt.isoformat().replace("+00:00", "Z")

    async def latest_by_host(self, session: AsyncSession) -> list[dict]:
        subq = (
            select(MetricPoint.host_id, func.max(MetricPoint.ts).label("max_ts"))
            .group_by(MetricPoint.host_id)
            .subquery()
        )
        stmt = (
            select(MetricPoint)
            .join(subq, (MetricPoint.host_id == subq.c.host_id) & (MetricPoint.ts == subq.c.max_ts))
            .order_by(MetricPoint.host_id)
        )
        rows = (await session.execute(stmt)).scalars().all()
        return [
            {
                "host_id": r.host_id,
                "ts": self._ts_utc_z(r.ts),
                "latency_ms": r.latency_ms,
                "packet_loss_pct": r.packet_loss_pct,
                "jitter_ms": r.jitter_ms,
                "uptime_pct": r.uptime_pct,
                "status": r.status,
            }
            for r in rows
        ]

    async def series(self, session: AsyncSession, host_id: int, window_seconds: int) -> list[dict]:
        cutoff = datetime.utcnow() - timedelta(seconds=window_seconds)
        stmt = select(MetricPoint).where(MetricPoint.host_id == host_id, MetricPoint.ts >= cutoff).order_by(MetricPoint.ts)
        rows = (await session.execute(stmt)).scalars().all()
        return [
            {
                "ts": self._ts_utc_z(r.ts),
                "latency_ms": r.latency_ms,
                "packet_loss_pct": r.packet_loss_pct,
                "jitter_ms": r.jitter_ms,
                "status": r.status,
            }
            for r in rows
        ]


metrics_service = MetricsService()
