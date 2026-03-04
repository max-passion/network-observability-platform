import asyncio
from icmplib import traceroute


async def run_traceroute(address: str, max_hops: int = 15) -> list[dict]:
    def _trace():
        hops = traceroute(address, max_hops=max_hops)
        formatted = []
        for hop in hops:
            formatted.append(
                {
                    "distance": hop.distance,
                    "address": hop.address,
                    "avg_rtt": float(hop.avg_rtt or 0.0),
                    "packets_sent": hop.packets_sent,
                    "packets_received": hop.packets_received,
                }
            )
        return formatted

    try:
        return await asyncio.to_thread(_trace)
    except Exception:
        return []
