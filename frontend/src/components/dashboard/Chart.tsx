import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  LabelList,
  ReferenceLine,
  ResponsiveContainer,
} from "recharts";

import type { AlgorithmResult, ComparisonResult } from "../../types/optimization";

interface ChartRow {
  zone: string;
  // Baseline: water the zone needs (its demand in this run), in m³.
  need: number;
  percent: Record<string, number>;
  water: Record<string, number>;
}

// Value labels on the bars only fit while there are few zones.
const MAX_ZONES_WITH_LABELS = 4;

const formatNumber = (value: number) => Number(value.toFixed(2)).toString();

export default function Chart({
  results,
}: {
  results: ComparisonResult | null;
}) {
  // Same color per algorithm as the allocation table.
  const series = results
    ? ([
        { name: "QAOA", result: results.qaoa, color: "#0891B2" },
        { name: "VQE", result: results.vqe, color: "#7C3AED" },
        { name: "Greedy", result: results.greedy, color: "#10B981" },
        {
          name: "Simulated Annealing",
          result: results.simulatedAnnealing,
          color: "#F59E0B",
        },
      ].filter(
        (item): item is { name: string; result: AlgorithmResult; color: string } =>
          item.result !== undefined,
      ))
    : [];

  const chartData: ChartRow[] = series.length > 0
    ? series[0].result.allocations.map((first) => {
        const row: ChartRow = {
          zone: first.zone,
          need: first.allocatedWater + first.unmetDemand,
          percent: {},
          water: {},
        };
        for (const { name, result } of series) {
          const allocation = result.allocations.find(
            (item) => item.zone === first.zone,
          );
          row.percent[name] = (allocation?.fulfillmentRate ?? 0) * 100;
          row.water[name] = allocation?.allocatedWater ?? 0;
        }
        return row;
      })
    : [];

  return (
    <div className="rounded-xl border bg-white p-5">
      <div className="mb-5">
        <h2 className="text-lg font-semibold text-slate-800">
          Water Received vs. Water Needed
        </h2>
      </div>

      {results && chartData.length > 0 ? (
        <div className="h-96 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              barGap={2}
              margin={{ top: 24, right: 8, bottom: 0, left: 0 }}
            >
              <CartesianGrid vertical={false} stroke="#E2E8F0" />
              <XAxis
                dataKey="zone"
                height={48}
                tickLine={false}
                stroke="#94A3B8"
                tick={({ x, y, payload }) => (
                  <text x={x} y={Number(y) + 12} textAnchor="middle" fontSize={13}>
                    <tspan x={x} fill="#1E293B" fontWeight={600}>
                      {payload.value}
                    </tspan>
                    <tspan x={x} dy={17} fill="#64748B" fontSize={12}>
                      needs {formatNumber(chartData[payload.index]?.need ?? 0)} m³
                    </tspan>
                  </text>
                )}
              />
              <YAxis
                domain={[0, 100]}
                ticks={[0, 25, 50, 75, 100]}
                tickFormatter={(value) => `${value}%`}
                tick={{ fill: "#64748B", fontSize: 12 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                cursor={{ fill: "#F1F5F9" }}
                itemStyle={{ color: "#334155" }}
                labelFormatter={(zone) => {
                  const row = chartData.find((item) => item.zone === zone);
                  return `${zone}: needs ${formatNumber(row?.need ?? 0)} m³`;
                }}
                formatter={(value, name, item) => [
                  `${formatNumber(item.payload.water[String(name)])} m³ (${Math.round(Number(value))}%)`,
                  name,
                ]}
              />
              <Legend
                itemSorter={null}
                formatter={(name) => <span className="text-slate-600">{name}</span>}
              />
              {series.map(({ name, color }) => (
                <Bar
                  key={name}
                  name={name}
                  dataKey={(row: ChartRow) => row.percent[name]}
                  fill={color}
                  maxBarSize={36}
                  radius={[4, 4, 0, 0]}
                >
                  {chartData.length <= MAX_ZONES_WITH_LABELS && (
                    <LabelList
                      position="insideTop"
                      offset={-16}
                      fill="#334155"
                      fontSize={11}
                      formatter={(value) => `${Math.round(Number(value))}%`}
                    />
                  )}
                </Bar>
              ))}
              <ReferenceLine
                y={100}
                stroke="#334155"
                strokeWidth={1.5}
                strokeDasharray="6 4"
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="flex h-64 items-center justify-center text-slate-500">
          {results
            ? "No allocation results are available to chart."
            : "Run optimization to view the comparison chart."}
        </div>
      )}
    </div>
  );
}
