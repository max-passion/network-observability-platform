import asyncio
import platform
import re

def _parse_rtt_ms(output: str) -> float:
    # Handles typical formats:
    # - Windows: "time=23ms" or "time<1ms"
    # - Linux/macOS: "time=23.4 ms"
    m = re.search(r"time[=<]\\s*([0-9]+(?:\\.[0-9]+)?)\\s*ms", output, re.IGNORECASE)
    if m:
        return float(m.group(1))
    if re.search(r"time<\\s*1\\s*ms", output, re.IGNORECASE):
        return 1.0
    return 0.0


async def _probe_subprocess(target: str) -> tuple[float, float]:
    is_windows = platform.system().lower().startswith("win")
    cmd = ["ping", "-n" if is_windows else "-c", "1", target]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=4)
        text = (stdout or b"").decode(errors="ignore") + "\n" + (stderr or b"").decode(errors="ignore")
        if proc.returncode == 0:
            return _parse_rtt_ms(text), 0.0
        return 0.0, 100.0
    except asyncio.CancelledError:
        raise
    except Exception:
        return 0.0, 100.0


async def ping_summary(targets: list[str]) -> dict[str, float]:
    if not targets:
        return {"avg_latency": 0.0, "avg_loss": 0.0}

    results = await asyncio.gather(*(_probe_subprocess(target) for target in targets))
    lat = sum(r[0] for r in results) / len(results)
    loss = sum(r[1] for r in results) / len(results)
    return {"avg_latency": lat, "avg_loss": loss}
