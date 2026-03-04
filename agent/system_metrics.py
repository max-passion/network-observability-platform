import psutil


_last = psutil.net_io_counters()


def collect_system_metrics(interval_seconds: int) -> dict[str, float]:
    global _last
    cpu_pct = psutil.cpu_percent(interval=0.2)
    memory_pct = psutil.virtual_memory().percent
    mount = psutil.disk_partitions()[0].mountpoint if psutil.disk_partitions() else "/"
    disk_pct = psutil.disk_usage(mount).percent

    now = psutil.net_io_counters()
    sent = max(now.bytes_sent - _last.bytes_sent, 0)
    recv = max(now.bytes_recv - _last.bytes_recv, 0)
    _last = now

    net_sent_kbps = (sent * 8 / 1000) / max(interval_seconds, 1)
    net_recv_kbps = (recv * 8 / 1000) / max(interval_seconds, 1)

    return {
        "cpu_pct": cpu_pct,
        "memory_pct": memory_pct,
        "disk_pct": disk_pct,
        "net_sent_kbps": net_sent_kbps,
        "net_recv_kbps": net_recv_kbps,
    }
