import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import LatencyChart from "../components/LatencyChart";
import PacketLossChart from "../components/PacketLossChart";
import { getSeries, MetricRow } from "../services/api";

export default function HostDetailPage() {
  const { hostId } = useParams();
  const [series, setSeries] = useState<MetricRow[]>([]);
  const [windowSeconds, setWindowSeconds] = useState(600);

  useEffect(() => {
    if (!hostId) return;
    void getSeries(Number(hostId), windowSeconds).then(setSeries);
  }, [hostId, windowSeconds]);

  return (
    <main className="mx-auto max-w-7xl p-4 md:p-8">
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-2xl font-bold">Host Detail #{hostId}</h1>
        <Link to="/" className="text-sky-700 hover:underline">
          Back to Dashboard
        </Link>
      </div>

      <div className="mb-4 flex gap-2">
        <button className="rounded bg-slate-200 px-3 py-1" onClick={() => setWindowSeconds(60)}>
          60s
        </button>
        <button className="rounded bg-slate-200 px-3 py-1" onClick={() => setWindowSeconds(600)}>
          10m
        </button>
        <button className="rounded bg-slate-200 px-3 py-1" onClick={() => setWindowSeconds(86400)}>
          24h
        </button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <LatencyChart data={series} />
        <PacketLossChart data={series} />
      </div>
    </main>
  );
}
