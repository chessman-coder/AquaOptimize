import { Scale, Droplets, Cpu, ThermometerSun } from "lucide-react";

import SummaryCards from "../components/dashboard/SummaryCards";
import AllocationTable from "../components/dashboard/AllocationTable";
import Chart from "../components/dashboard/Chart";
import { useWater } from "../context/WaterContext";
import type { AlgorithmResult } from "../types/optimization";

export default function Dashboard() {
  const { waterInput, results } = useWater();
  const algorithms: Array<{
    key: string;
    name: string;
    description: string;
    icon: typeof Scale;
    iconStyle: string;
    result: AlgorithmResult;
  }> = [];
  if (results?.qaoa) algorithms.push({
    key: "qaoa",
    name: "QAOA",
    description: "Quantum Approximate Optimization",
    icon: Scale,
    iconStyle: "bg-cyan-50 text-cyan-700",
    result: results.qaoa,
  });
  if (results?.vqe) algorithms.push({
    key: "vqe",
    name: "VQE",
    description: "Variational Quantum Eigensolver",
    icon: Cpu,
    iconStyle: "bg-violet-50 text-violet-700",
    result: results.vqe,
  });
  if (results?.greedy) algorithms.push({
    key: "greedy",
    name: "Greedy",
    description: "Priority-based classical baseline",
    icon: Droplets,
    iconStyle: "bg-emerald-50 text-emerald-700",
    result: results.greedy,
  });
  if (results?.simulatedAnnealing) algorithms.push({
    key: "simulatedAnnealing",
    name: "Simulated Annealing",
    description: "Stochastic classical baseline",
    icon: ThermometerSun,
    iconStyle: "bg-amber-50 text-amber-700",
    result: results.simulatedAnnealing,
  });

  if (waterInput.zones.length === 0) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">
            Water Distribution Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Monitor water allocation and compare optimization results.
          </p>
        </div>

        <div
          role="status"
          className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-amber-800"
        >
          <h2 className="font-semibold">No data available</h2>
          <p className="mt-1 text-sm">
            Add agricultural zones on the Data Input page to see dashboard
            metrics and allocation comparisons.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Heading */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">
            Water Distribution Dashboard
          </h1>

          <p className="mt-1 text-sm text-slate-500">
            Monitor water allocation and compare optimization results.
          </p>
        </div>

        <div className="w-fit rounded-lg bg-sky-50 px-3 py-2 text-xs font-medium text-sky-700">
          User Data
        </div>
      </div>

      {/* Summary Cards */}
      <SummaryCards />

      {/* Algorithm Comparison */}
      <div>
        <h2 className="mb-4 text-lg font-semibold text-slate-800">
          Algorithm Comparison
        </h2>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {algorithms.length > 0 ? algorithms.map((algorithm) => {
            const Icon = algorithm.icon;
            const allocated = algorithm.result.allocations.reduce(
              (total, allocation) => total + allocation.allocatedWater,
              0,
            );

            return (
              <div key={algorithm.key} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-center gap-3">
                  <div className={`rounded-lg p-3 ${algorithm.iconStyle}`}>
                    <Icon size={22} />
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-800">{algorithm.name}</h3>
                    <p className="text-xs text-slate-500">{algorithm.description}</p>
                  </div>
                </div>
                <div className="mt-5 grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-xs text-slate-500">Allocated Water</p>
                    <p className="mt-1 text-lg font-bold text-slate-800">{results ? `${allocated.toFixed(2)} m³` : "—"}</p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-500">Unmet Demand</p>
                    <p className="mt-1 text-lg font-bold text-slate-800">{algorithm.result.unmetDemand.toFixed(2)} m³</p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-500">Execution Time</p>
                    <p className="mt-1 font-semibold text-slate-700">{algorithm.result.executionTime.toFixed(3)} s</p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-500">Fairness</p>
                    <p className="mt-1 font-semibold text-slate-700">{algorithm.result.fairnessScore.toFixed(3)}</p>
                  </div>
                  <div>
                    <p className="text-xs text-slate-500">Objective</p>
                    <p className="mt-1 font-semibold text-slate-700">{algorithm.result.objectiveValue.toFixed(3)}</p>
                  </div>
                </div>
              </div>
            );
          }) : (
            <div className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-500 md:col-span-2 xl:col-span-4">
              Run a comparison on the Optimization page to see QAOA, VQE, Greedy, and Simulated Annealing results.
            </div>
          )}
        </div>
      </div>

      {/* Allocation Table */}
      <AllocationTable zones={waterInput.zones} results={results} />

      <Chart results={results} />

    </div>
  );
}
