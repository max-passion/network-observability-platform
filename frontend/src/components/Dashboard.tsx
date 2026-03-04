import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import HostTable from "./HostTable";
import LatencyChart from "./LatencyChart";
import PacketLossChart from "./PacketLossChart";
import { createHost, deleteHost, getHosts, getLatestMetrics, getSeries, Host, MetricRow, metricsWsUrl } from "../services/api";

function normalizeMetricTs<T extends { ts: string }>(item: T): T {
  const hasTimezone = /(?:Z|[+-]\d{2}:\d{2})$/.test(item.ts);
  return hasTimezone ? item : { ...item, ts: `${item.ts}Z` };
}

export default function Dashboard() {
  const [hosts, setHosts] = useState<Host[]>([]);
  const [metrics, setMetrics] = useState<MetricRow[]>([]);
  const [series, setSeries] = useState<MetricRow[]>([]);
  const [selectedHostId, setSelectedHostId] = useState<number | null>(null);
  const [windowSeconds, setWindowSeconds] = useState(600);
  const [wsConnected, setWsConnected] = useState(false);
  const [lastUpdateTs, setLastUpdateTs] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);
  const timeoutAlertSentRef = useRef(false);
  const offlineNotifiedRef = useRef<Set<number>>(new Set());
  const [notifPerm, setNotifPerm] = useState<NotificationPermission>(
    typeof window !== "undefined" && "Notification" in window ? Notification.permission : "denied",
  );
  const isAdmin = localStorage.getItem("auth_role") === "admin";
  const maxPoints = useMemo(() => {
    if (windowSeconds <= 60) return 120;
    if (windowSeconds <= 600) return 600;
    return 1200;
  }, [windowSeconds]);

  const appendSeriesPoint = useCallback(
    (item: MetricRow, stampNow = false) => {
      setSeries((prev) => {
        const point: MetricRow = stampNow ? { ...item, ts: new Date().toISOString() } : item;
        return [...prev.slice(-(maxPoints - 1)), point];
      });
    },
    [maxPoints],
  );

  const refresh = useCallback(async () => {
    try {
      const [h, m] = await Promise.all([getHosts(), getLatestMetrics()]);
      const normalized = m.map(normalizeMetricTs);
      setHosts(h);
      setMetrics(normalized);
      setLastUpdateTs(Date.now());
      if (h.length > 0 && selectedHostId === null) {
        setSelectedHostId(h[0].id);
      }
      if (selectedHostId !== null) {
        const latestSelected = normalized.find((x) => x.host_id === selectedHostId);
        if (latestSelected) appendSeriesPoint(latestSelected, true);
      }
    } catch {
      // Ignore transient refresh errors while websocket reconnects.
    }
  }, [appendSeriesPoint, selectedHostId]);

  useEffect(() => {
    void refresh();
    const pollId = window.setInterval(() => {
      void refresh();
    }, 1000);
    return () => window.clearInterval(pollId);
  }, [refresh]);

  useEffect(() => {
    if (selectedHostId === null) return;
    void getSeries(selectedHostId, windowSeconds)
      .then((rows) => setSeries(rows.map(normalizeMetricTs)))
      .catch(() => {});
  }, [selectedHostId, windowSeconds]);

  useEffect(() => {
    const connect = () => {
      const ws = new WebSocket(metricsWsUrl());
      wsRef.current = ws;
      ws.onopen = () => setWsConnected(true);
      ws.onclose = () => {
        setWsConnected(false);
        reconnectTimerRef.current = window.setTimeout(connect, 1000);
      };
      ws.onerror = () => {
        setWsConnected(false);
      };
      ws.onmessage = (ev) => {
        const item = normalizeMetricTs(JSON.parse(ev.data) as MetricRow);
        setLastUpdateTs(Date.now());
        setMetrics((prev) => {
          const rest = prev.filter((p) => p.host_id !== item.host_id);
          return [...rest, item];
        });
        if (selectedHostId !== null && item.host_id === selectedHostId) {
          appendSeriesPoint(item);
        }
      };
    };

    connect();
    return () => {
      if (reconnectTimerRef.current) window.clearTimeout(reconnectTimerRef.current);
      wsRef.current?.close();
    };
  }, [appendSeriesPoint, selectedHostId, windowSeconds]);

  useEffect(() => {
    const id = window.setInterval(() => {
      if (!lastUpdateTs) return;
      const stale = Date.now() - lastUpdateTs >= 5000;
      if (!stale) {
        timeoutAlertSentRef.current = false;
        return;
      }
      if (timeoutAlertSentRef.current) return;
      timeoutAlertSentRef.current = true;
      if ("Notification" in window && Notification.permission === "granted") {
        new Notification("Network Monitor Timeout", {
          body: "No fresh metric received for 5 seconds.",
        });
      }
    }, 1000);
    return () => window.clearInterval(id);
  }, [lastUpdateTs]);

  const outageCount = useMemo(() => metrics.filter((m) => m.status === "offline").length, [metrics]);
  const hostById = useMemo(() => new Map(hosts.map((h) => [h.id, h])), [hosts]);
  const streamStatus = useMemo(() => {
    if (wsConnected) return "Connected";
    if (lastUpdateTs && Date.now() - lastUpdateTs < 15000) return "Polling";
    return "Reconnecting";
  }, [wsConnected, lastUpdateTs]);
  const lastUpdateLabel = useMemo(() => {
    if (!lastUpdateTs) return "No data yet";
    return new Date(lastUpdateTs).toLocaleTimeString();
  }, [lastUpdateTs]);

  useEffect(() => {
    const currentlyOffline = new Set<number>(metrics.filter((m) => m.status === "offline").map((m) => m.host_id));

    for (const hostId of currentlyOffline) {
      if (offlineNotifiedRef.current.has(hostId)) continue;
      offlineNotifiedRef.current.add(hostId);
      if ("Notification" in window && Notification.permission === "granted") {
        const host = hostById.get(hostId);
        new Notification("Host Offline", {
          body: `${host?.name ?? `Host ${hostId}`} (${host?.address ?? "unknown IP"}) is not reachable.`,
        });
      }
    }

    for (const hostId of Array.from(offlineNotifiedRef.current)) {
      if (!currentlyOffline.has(hostId)) {
        offlineNotifiedRef.current.delete(hostId);
      }
    }
  }, [hostById, metrics]);

  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-3">
        <div className="rounded-xl bg-panel p-4 shadow">
          <p className="text-xs uppercase text-gray-500">Total Hosts</p>
          <p className="text-3xl font-bold">{hosts.length}</p>
        </div>
        <div className="rounded-xl bg-panel p-4 shadow">
          <p className="text-xs uppercase text-gray-500">Current Outages</p>
          <p className="text-3xl font-bold text-bad">{outageCount}</p>
        </div>
        <div className="rounded-xl bg-panel p-4 shadow">
          <p className="text-xs uppercase text-gray-500">Live Stream</p>
          <p className={`text-3xl font-bold ${streamStatus === "Connected" ? "text-ok" : streamStatus === "Polling" ? "text-sky-700" : "text-warn"}`}>
            {streamStatus}
          </p>
          <p className="text-xs text-gray-500">Last update: {lastUpdateLabel}</p>
          {"Notification" in window && notifPerm !== "granted" && (
            <button
              className="mt-2 rounded bg-slate-200 px-2 py-1 text-xs"
              onClick={async () => {
                const p = await Notification.requestPermission();
                setNotifPerm(p);
              }}
            >
              Enable Windows Notifications
            </button>
          )}
        </div>
      </div>

      {isAdmin && (
        <div className="rounded-xl bg-panel p-4 shadow">
          <h2 className="mb-3 text-lg font-semibold">Add Host</h2>
          <div className="grid gap-2 md:grid-cols-3">
            <input className="rounded border p-2" placeholder="host name" value={name} onChange={(e) => setName(e.target.value)} />
            <input className="rounded border p-2" placeholder="8.8.8.8 or server" value={address} onChange={(e) => setAddress(e.target.value)} />
            <button
              className="rounded bg-sky-700 px-4 py-2 text-white"
              onClick={async () => {
                await createHost({ name, address, interval_seconds: 1 });
                setName("");
                setAddress("");
                await refresh();
              }}
            >
              Add
            </button>
          </div>
        </div>
      )}

      <HostTable
        hosts={hosts}
        metrics={metrics}
        isAdmin={isAdmin}
        onDelete={async (hostId) => {
          await deleteHost(hostId);
          await refresh();
        }}
      />
      <div className="flex flex-wrap items-center gap-2 rounded-xl bg-panel p-4 shadow">
        <span className="text-sm font-medium">Chart Host:</span>
        <select
          className="rounded border px-2 py-1"
          value={selectedHostId ?? ""}
          onChange={(e) => setSelectedHostId(e.target.value ? Number(e.target.value) : null)}
        >
          {hosts.map((h) => (
            <option key={h.id} value={h.id}>
              {h.name} ({h.address})
            </option>
          ))}
        </select>
        <button className={`rounded px-3 py-1 ${windowSeconds === 60 ? "bg-sky-700 text-white" : "bg-slate-200"}`} onClick={() => setWindowSeconds(60)}>
          60s
        </button>
        <button className={`rounded px-3 py-1 ${windowSeconds === 600 ? "bg-sky-700 text-white" : "bg-slate-200"}`} onClick={() => setWindowSeconds(600)}>
          10m
        </button>
        <button className={`rounded px-3 py-1 ${windowSeconds === 86400 ? "bg-sky-700 text-white" : "bg-slate-200"}`} onClick={() => setWindowSeconds(86400)}>
          24h
        </button>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <LatencyChart data={series} />
        <PacketLossChart data={series} />
      </div>
    </div>
  );
}
