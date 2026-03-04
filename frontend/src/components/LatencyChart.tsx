import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { MetricRow } from "../services/api";

type Props = { data: MetricRow[] };

export default function LatencyChart({ data }: Props) {
  return (
    <div className="rounded-xl bg-panel p-4 shadow">
      <h3 className="mb-2 text-base font-semibold">Latency</h3>
      <div className="h-64">
        <ResponsiveContainer>
          <LineChart data={data}>
            <XAxis dataKey="ts" tickFormatter={(v) => new Date(v).toLocaleTimeString()} minTickGap={40} />
            <YAxis unit="ms" />
            <Tooltip labelFormatter={(v) => new Date(v).toLocaleString()} />
            <Line type="monotone" dataKey="latency_ms" stroke="#0284c7" dot={false} strokeWidth={2} connectNulls isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
