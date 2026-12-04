import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

import type { AlgorithmResult, ComparisonResult } from "../../types/optimization";

export default function Chart({
  results,
}: {
  results: ComparisonResult | null;
}) {
  const series = results
    ? ([
        { name: "QAOA", result: results.qaoa, color: "#0D9488" },
        { name: "VQE", result: results.vqe, color: "#7C3AED" },
        { name: "Greedy", result: results.greedy, color: "#F59E0B" },
        {
          name: "Simulated Annealing",
          result: results.simulatedAnnealing,
          color: "#D97706",
        },
      ].filter(
        (item): item is { name: string; result: AlgorithmResult; color: string } =>
          item.result !== undefined,
      ))
    : [];
  const chartData = series.length > 0
    ? series[0].result.allocations.map((allocation) => {
        const row: Record<string, string | number> = { zone: allocation.zone };
        for (const item of series) {
          row[item.name] =
            item.result.allocations.find((result) => result.zone === allocation.zone)
              ?.allocatedWater ?? 0;
        }
        return row;
      })
    : [];
  return (
    <>
      <div className="rounded-xl border bg-white p-5">
        <div className="mb-5">
          <h2 className="text-lg font-semibold text-slate-800">
            Water Allocation Comparison
          </h2>
          <p className="text-sm text-slate-500">
            Compare allocated water for each zone
          </p>
        </div>

        {results && chartData.length > 0 ? (
          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="zone" />
                <YAxis
                  label={{
                    value: "Water (m³)",
                    angle: -90,
                    position: "insideLeft",
                  }}
                />
                <Tooltip />
                <Legend />
                {series.map((item) => (
                  <Bar key={item.name} dataKey={item.name} fill={item.color} />
                ))}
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
    </>
  );
}
