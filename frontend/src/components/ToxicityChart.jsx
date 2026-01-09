import { Pie, PieChart, Tooltip, Cell, ResponsiveContainer } from "recharts";
import { bandColors } from "../utils";

const tooltipStyle = {
  background: "#0f172a",
  border: "1px solid #1f2937",
  color: "#e5e7eb",
  padding: "8px 10px",
  borderRadius: "10px",
  fontSize: "12px",
};

export function ToxicityChart({ data }) {
  if (!data || data.length === 0) return <p className="muted">No data yet.</p>;
  const total = data.reduce((acc, d) => acc + d.value, 0) || 1;
  const normalized = data.map((d) => ({ ...d, value: d.value / total }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <PieChart>
        <Pie
          dataKey="value"
          data={normalized}
          cx="50%"
          cy="50%"
          innerRadius={50}
          outerRadius={80}
          paddingAngle={4}
          stroke="none"
        >
          {normalized.map((entry) => (
            <Cell key={entry.band} fill={bandColors[entry.band]} />
          ))}
        </Pie>
        <Tooltip
          formatter={(value, name, entry) => [
            `${Math.round(value * 100)}%`,
            entry.payload.name,
          ]}
          contentStyle={tooltipStyle}
        />
      </PieChart>
    </ResponsiveContainer>
  );
}
