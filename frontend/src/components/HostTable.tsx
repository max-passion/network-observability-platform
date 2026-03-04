import { Link } from "react-router-dom";

import { Host, MetricRow } from "../services/api";

type Props = {
  hosts: Host[];
  metrics: MetricRow[];
  isAdmin?: boolean;
  onDelete?: (hostId: number) => void;
};

function statusColor(status?: string): string {
  if (status === "offline") return "text-bad";
  if (status === "degraded") return "text-warn";
  return "text-ok";
}

export default function HostTable({ hosts, metrics, isAdmin, onDelete }: Props) {
  const latestByHost = new Map(metrics.map((m) => [m.host_id, m]));

  return (
    <div className="rounded-xl bg-panel p-4 shadow">
      <h2 className="mb-3 text-lg font-semibold">Hosts</h2>
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b">
            <th className="py-2 text-left">Host</th>
            <th className="py-2 text-left">Address</th>
            <th className="py-2 text-left">Status</th>
            <th className="py-2 text-right">Latency</th>
            <th className="py-2 text-right">Loss</th>
            <th className="py-2 text-right">Uptime</th>
            {isAdmin && <th className="py-2 text-right">Actions</th>}
          </tr>
        </thead>
        <tbody>
          {hosts.map((h) => {
            const m = latestByHost.get(h.id);
            return (
              <tr key={h.id} className="border-b last:border-0">
                <td className="py-2">
                  <Link to={`/hosts/${h.id}`} className="font-medium text-sky-700 hover:underline">
                    {h.name}
                  </Link>
                </td>
                <td className="py-2">{h.address}</td>
                <td className={`py-2 font-medium ${statusColor(m?.status)}`}>{m?.status ?? "unknown"}</td>
                <td className="py-2 text-right">{(m?.latency_ms ?? 0).toFixed(1)} ms</td>
                <td className="py-2 text-right">{(m?.packet_loss_pct ?? 0).toFixed(1)}%</td>
                <td className="py-2 text-right">{(m?.uptime_pct ?? 0).toFixed(2)}%</td>
                {isAdmin && (
                  <td className="py-2 text-right">
                    <button
                      className="rounded bg-red-100 px-2 py-1 text-xs text-red-700 hover:bg-red-200"
                      onClick={() => onDelete?.(h.id)}
                    >
                      Remove
                    </button>
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
