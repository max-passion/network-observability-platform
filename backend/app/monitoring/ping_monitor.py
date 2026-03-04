import asyncio
import platform
import shutil

from icmplib import ping


async def ping_target(address: str, packets: int = 4, timeout: float = 1.0) -> dict:
    def _run_ping():
        result = ping(address, count=packets, timeout=timeout, privileged=False)
        return {
            "is_up": result.is_alive,
            "avg_rtt": float(result.avg_rtt or 0.0),
            "packet_loss": float(result.packet_loss or 100.0),
            "jitter": float(result.jitter or 0.0),
        }

    return await asyncio.to_thread(_run_ping)


async def fallback_ping(address: str) -> dict:
    ping_bin = shutil.which("ping") or "ping"
    is_windows = platform.system().lower().startswith("win")
    cmd = [ping_bin, "-n" if is_windows else "-c", "1", address]
    proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    await proc.communicate()
    return {
        "is_up": proc.returncode == 0,
        "avg_rtt": 0.0,
        "packet_loss": 0.0 if proc.returncode == 0 else 100.0,
        "jitter": 0.0,
    }
