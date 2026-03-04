from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from prometheus_client import Gauge
from sqlalchemy import select

from app.alerts.alert_manager import AlertDispatcher
from app.alerts.telegram_alert import load_alert_config
from app.database.db import AsyncSessionLocal
from app.database.models import EventLog, Host, MetricPoint
from app.monitoring.http_monitor import dns_check, http_health
from app.monitoring.ping_monitor import fallback_ping, ping_target
from app.monitoring.traceroute_monitor import run_traceroute
from app.services.ws_manager import WebSocketManager
from app.utils.logger import setup_logger, structured_log

ping_latency_gauge = Gauge("ping_latency", "Ping latency ms", ["host"])
packet_loss_gauge = Gauge("packet_loss", "Packet loss percent", ["host"])
uptime_gauge = Gauge("uptime", "Uptime percentage", ["host"])
agent_status_gauge = Gauge("agent_status", "Agent online status", ["agent"])


def utc_now_z() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class HostMonitorManager:
    def __init__(self, ws_manager: WebSocketManager):
        self.ws_manager = ws_manager
        self.tasks: dict[int, asyncio.Task] = {}
        self.running = False
        self.fail_counts = defaultdict(int)
        self.total_counts = defaultdict(int)
        self.success_counts = defaultdict(int)
        self.last_status: dict[int, str] = {}
        self.alert_cooldown = defaultdict(lambda: datetime.utcnow() - timedelta(minutes=5))
        self.dispatcher = AlertDispatcher(config=load_alert_config())
        self.logger = setup_logger()

    async def start(self) -> None:
        self.running = True
        await self.reload_hosts()

    async def stop(self) -> None:
        self.running = False
        for task in self.tasks.values():
            task.cancel()
        self.tasks.clear()

    async def reload_hosts(self) -> None:
        async with AsyncSessionLocal() as session:
            hosts = (await session.execute(select(Host).where(Host.is_active == True))).scalars().all()
        current = set(self.tasks.keys())
        wanted = {h.id for h in hosts}

        for host_id in current - wanted:
            self.tasks[host_id].cancel()
            del self.tasks[host_id]

        for host in hosts:
            if host.id not in self.tasks:
                self.tasks[host.id] = asyncio.create_task(self._run_host_loop(host))

    async def _run_host_loop(self, host: Host) -> None:
        while self.running:
            try:
                ping_result = await ping_target(host.address)
            except Exception:
                ping_result = await fallback_ping(host.address)

            if ping_result["is_up"]:
                self.fail_counts[host.id] = 0
                self.success_counts[host.id] += 1
            else:
                self.fail_counts[host.id] += 1

            self.total_counts[host.id] += 1
            uptime_pct = (self.success_counts[host.id] / max(self.total_counts[host.id], 1)) * 100

            http_result = await http_health(host.check_http_url) if host.check_http_url else None
            dns_result = await dns_check(host.check_dns_name) if host.check_dns_name else None

            status = "healthy"
            if self.fail_counts[host.id] >= 3:
                status = "offline"
            elif ping_result["packet_loss"] >= host.packet_loss_threshold or ping_result["avg_rtt"] >= host.latency_threshold_ms:
                status = "degraded"

            diagnostics = {
                "http": http_result,
                "dns": dns_result,
                "suggestion": self._suggest_cause(ping_result, dns_result),
            }
            if status == "offline":
                diagnostics["traceroute"] = await run_traceroute(host.address)

            async with AsyncSessionLocal() as session:
                metric = MetricPoint(
                    host_id=host.id,
                    latency_ms=ping_result["avg_rtt"],
                    packet_loss_pct=ping_result["packet_loss"],
                    jitter_ms=ping_result["jitter"],
                    uptime_pct=uptime_pct,
                    response_time_ms=(http_result or {}).get("response_time_ms", ping_result["avg_rtt"]),
                    status=status,
                    diagnostics=diagnostics,
                )
                session.add(metric)
                await session.commit()

            ping_latency_gauge.labels(host=host.name).set(ping_result["avg_rtt"])
            packet_loss_gauge.labels(host=host.name).set(ping_result["packet_loss"])
            uptime_gauge.labels(host=host.name).set(uptime_pct)

            await self.ws_manager.broadcast(
                {
                    "type": "metric",
                    "host_id": host.id,
                    "host": host.name,
                    "ts": utc_now_z(),
                    "latency_ms": ping_result["avg_rtt"],
                    "packet_loss_pct": ping_result["packet_loss"],
                    "jitter_ms": ping_result["jitter"],
                    "uptime_pct": uptime_pct,
                    "status": status,
                }
            )

            await self._process_alerts(host, status, ping_result)
            self.last_status[host.id] = status
            await asyncio.sleep(max(host.interval_seconds, 1))

    async def _process_alerts(self, host: Host, status: str, ping_result: dict) -> None:
        prev = self.last_status.get(host.id)
        key = f"{host.id}:{status}"
        now = datetime.utcnow()

        if prev == status and now - self.alert_cooldown[key] < timedelta(minutes=2):
            return

        message = None
        if status == "offline" and prev != "offline":
            message = f"ALERT: {host.name} is offline (3 consecutive failures)"
        elif status == "degraded" and ping_result["packet_loss"] >= host.packet_loss_threshold:
            message = f"ALERT: {host.name} packet loss {ping_result['packet_loss']:.1f}%"
        elif status == "degraded" and ping_result["avg_rtt"] >= host.latency_threshold_ms:
            message = f"ALERT: {host.name} high latency {ping_result['avg_rtt']:.1f} ms"
        elif status == "healthy" and prev in {"offline", "degraded"}:
            message = f"RECOVERY: {host.name} recovered"

        if not message:
            return

        self.alert_cooldown[key] = now
        await self.dispatcher.send_telegram(message)
        await self.dispatcher.send_discord(message)
        try:
            await self.dispatcher.send_email("Network Observability Alert", message)
        except Exception:
            pass

        structured_log(self.logger, "alert", host=host.name, status=status, message=message)

        async with AsyncSessionLocal() as session:
            session.add(EventLog(host_id=host.id, level="warning", event_type="alert", message=message, payload={"status": status}))
            await session.commit()

    def _suggest_cause(self, ping_result: dict, dns_result: dict | None) -> str:
        if dns_result and not dns_result.get("ok"):
            return "Possible DNS problem"
        if ping_result["packet_loss"] > 40:
            return "Possible routing instability or ISP congestion"
        if ping_result["avg_rtt"] > 300:
            return "Possible server overload or long path latency"
        return "No obvious root cause detected"
