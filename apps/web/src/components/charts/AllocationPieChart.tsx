"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Sector, Tooltip } from "recharts";

const PIE_COLORS = ["#fafafa", "#a1a1aa", "#71717a", "#52525b", "#3f3f46", "#27272a"];

export type PieDatum = { name: string; value: number };

function AllocationTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number }>;
}) {
  if (!active || !payload?.length) return null;
  const item = payload[0];
  return (
    <div
      className="rounded-lg border border-white/10 px-3 py-2 text-sm"
      style={{ background: "#18181b" }}
    >
      <p style={{ color: "#fafafa", margin: 0 }}>{item.name}</p>
      <p style={{ color: "#e4e4e7", margin: "4px 0 0" }}>{item.value}%</p>
    </div>
  );
}

type Props = {
  data: PieDatum[];
  height?: number;
};

export function AllocationPieChart({ data, height = 260 }: Props) {
  if (data.length === 0) return null;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie
          data={data}
          dataKey="value"
          nameKey="name"
          cx="50%"
          cy="50%"
          outerRadius={90}
          activeShape={(props: unknown) => {
            const p = props as { outerRadius?: number };
            return (
              <Sector
                {...(props as object)}
                outerRadius={(p.outerRadius ?? 90) + 4}
                stroke="#fafafa"
                strokeWidth={2}
              />
            );
          }}
          label={({ name, value }) => ((value as number) > 5 ? `${name} ${value}%` : "")}
          labelLine={false}
        >
          {data.map((_, i) => (
            <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} stroke="#050505" />
          ))}
        </Pie>
        <Tooltip content={<AllocationTooltip />} />
      </PieChart>
    </ResponsiveContainer>
  );
}
