import asyncio
import contextlib
import sys

import httpx
import yaml

from ping_worker import ping_summary
from system_metrics import collect_system_metrics


async def main() -> None:
    with open("config.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    backend_url = cfg["backend_url"]
    interval = int(cfg.get("interval_seconds", 5))
    agent_id = cfg["agent_id"]
    host_name = cfg["host_name"]
    targets = cfg.get("ping_targets", [])

    client = httpx.AsyncClient(timeout=5)
    try:
        while True:
            try:
                sysm = collect_system_metrics(interval)
                netm = await ping_summary(targets)
                payload = {
                    "agent_id": agent_id,
                    "host_name": host_name,
                    **sysm,
                    "net_sent_kbps": sysm["net_sent_kbps"],
                    "net_recv_kbps": sysm["net_recv_kbps"],
                    "ping_latency_ms": netm["avg_latency"],
                    "ping_loss_pct": netm["avg_loss"],
                }
                # Backend ignores extra fields, keeping agent extensible.
                try:
                    await client.post(backend_url, json=payload)
                except Exception:
                    pass
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break
    finally:
        with contextlib.suppress(Exception):
            await client.aclose()


def run() -> None:
    if sys.platform.startswith("win"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    task = loop.create_task(main())
    try:
        loop.run_until_complete(task)
    except KeyboardInterrupt:
        task.cancel()
        with contextlib.suppress(Exception):
            loop.run_until_complete(asyncio.gather(task, return_exceptions=True))
        print("Agent stopped.")
    except OSError as exc:
        # Python 3.13 on Windows may emit WinError 10038 during forced shutdown.
        if getattr(exc, "winerror", None) != 10038:
            raise
    finally:
        with contextlib.suppress(Exception):
            loop.run_until_complete(loop.shutdown_asyncgens())
        with contextlib.suppress(Exception):
            loop.close()


if __name__ == "__main__":
    run()
