import socket
import time

import httpx


async def http_health(url: str, timeout: float = 3.0) -> dict:
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url)
        dt = (time.perf_counter() - t0) * 1000
        return {"ok": response.status_code < 500, "status_code": response.status_code, "response_time_ms": dt}
    except Exception:
        return {"ok": False, "status_code": 0, "response_time_ms": 0.0}


async def dns_check(name: str) -> dict:
    try:
        answer = socket.gethostbyname_ex(name)
        return {"ok": True, "resolved": answer[2]}
    except Exception:
        return {"ok": False, "resolved": []}
