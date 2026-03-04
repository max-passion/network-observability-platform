import { Area, AreaChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { MetricRow } from "../services/api";

type Props = { data: MetricRow[] };

export default function PacketLossChart({ data }: Props) {
  return (
    <div className="rounded-xl bg-panel p-4 shadow">
      <h3 className="mb-2 text-base font-semibold">Packet Loss</h3>
      <div className="h-64">
        <ResponsiveContainer>
          <AreaChart data={data}>
            <XAxis dataKey="ts" tickFormatter={(v) => new Date(v).toLocaleTimeString()} minTickGap={40} />
            <YAxis unit="%" />
            <Tooltip labelFormatter={(v) => new Date(v).toLocaleString()} />
            <Area type="monotone" dataKey="packet_loss_pct" stroke="#ef4444" fill="#fecaca" connectNulls isAnimationActive={false} />
            <Line type="monotone" dataKey="packet_loss_pct" stroke="#ef4444" dot={false} strokeWidth={1.5} connectNulls isAnimationActive={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
