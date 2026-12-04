import { useState } from "react";
import {
  Play,
  RotateCcw,
  CheckCircle2,
  Clock,
  Droplets,
  Scale,
  TrendingDown,
  Zap,
  Cpu,
  ThermometerSun,
} from "lucide-react";
import { runOptimization } from "../services/optimizationService";
import NumberInput from "../components/NumberInput";
import { useWater } from "../context/WaterContext";
import { DEFAULT_OPTIMIZATION_SETTINGS } from "../constants/optimization";
import { getApiErrorMessage } from "../services/api";
import type { AlgorithmResult } from "../types/optimization";

type AlgorithmStatus = "ready" | "running" | "completed";

export default function Optimization() {
  const [error, setError] = useState<string | null>(null);
  const {
    waterInput,
    results,
    setResults,
    optimizationSettings: settings,
    setOptimizationSettings: setSettings,
    isOptimizationRunning: isRunning,
    setIsOptimizationRunning: setIsRunning,
  } = useWater();
  // Derived from shared state so it is correct after switching screens.
  const status: AlgorithmStatus = isRunning
    ? "running"
    : results
      ? "completed"
      : "ready";
  const hasData = waterInput.zones.length > 0;
  const hasAvailableWater = waterInput.availableWater > 0;
  const totalDemand = waterInput.zones.reduce(
    (total, zone) => total + zone.demand,
    0,
  );
  const waterShortage = Math.max(totalDemand - waterInput.availableWater, 0);

  const handleRunOptimization = async () => {
    if (!hasData || !hasAvailableWater) return;

    setIsRunning(true);
    setError(null);
    setResults(null);

    try {
      const result = await runOptimization({
        availableWater: waterInput.availableWater,
        zones: waterInput.zones.map(({ zone, crop, demand, priority }) => ({
          zone,
          crop,
          demand,
          priority,
        })),
        ...settings,
      });

      setResults(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Optimization failed."));
    } finally {
      setIsRunning(false);
    }
  };

  const handleReset = () => {
    setResults(null);
    setError(null);
    setSettings(DEFAULT_OPTIMIZATION_SETTINGS);
  };

  const algorithms = [
    {
      name: "QAOA",
      description: "Quantum Approximate Optimization Algorithm",
      icon: Zap,
      color: "text-purple-600",
      bg: "bg-purple-50",
      border: "border-purple-200",
    },
    {
      name: "VQE",
      description: "Variational Quantum Eigensolver on the shared QUBO",
      icon: Cpu,
      color: "text-violet-600",
      bg: "bg-violet-50",
      border: "border-violet-200",
    },
    {
      name: "Greedy",
      description: "Priority-based allocation algorithm",
      icon: TrendingDown,
      color: "text-blue-600",
      bg: "bg-blue-50",
      border: "border-blue-200",
    },
    {
      name: "Simulated Annealing",
      description: "Classical stochastic optimization baseline",
      icon: ThermometerSun,
      color: "text-amber-600",
      bg: "bg-amber-50",
      border: "border-amber-200",
    },
  ];
  const resultRows: {
    label: string;
    value: (result: AlgorithmResult) => string;
  }[] = [
    {
      label: "Allocated Water",
      value: (result) =>
        `${result.allocations.reduce((total, item) => total + item.allocatedWater, 0)} m³`,
    },
    { label: "Unmet Demand", value: (result) => `${result.unmetDemand} m³` },
    {
      label: "Fairness Score",
      value: (result) => result.fairnessScore.toFixed(3),
    },
    {
      label: "Objective Value",
      value: (result) => result.objectiveValue.toFixed(4),
    },
    {
      label: "Execution Time",
      value: (result) => `${result.executionTime.toFixed(3)} s`,
    },
  ];
  const algorithmResults: Array<[string, AlgorithmResult]> = [];
  if (results?.qaoa) algorithmResults.push(["QAOA", results.qaoa]);
  if (results?.vqe) algorithmResults.push(["VQE", results.vqe]);
  if (results?.greedy) algorithmResults.push(["Greedy", results.greedy]);
  if (results?.simulatedAnnealing) {
    algorithmResults.push(["Simulated Annealing", results.simulatedAnnealing]);
  }

  return (
    <div className="space-y-6">
      {/* Page heading */}
      <div>
        <h1 className="text-2xl font-bold text-slate-800">
          Water Optimization
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Compare quantum and classical approaches using the selected simulation mode.
        </p>
      </div>

      {/* Input summary */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="font-semibold text-slate-800">Optimization Input</h2>
        <p className="mt-1 text-sm text-slate-500">
          Dataset summary used by both algorithms.
        </p>

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-lg bg-cyan-50 p-4">
            <Droplets className="mb-2 text-cyan-600" size={22} />
            <p className="text-sm text-slate-500">Available Water</p>
            <p className="mt-1 text-2xl font-bold text-slate-800">
              {waterInput.availableWater} m³
            </p>
          </div>

          <div className="rounded-lg bg-blue-50 p-4">
            <Scale className="mb-2 text-blue-600" size={22} />
            <p className="text-sm text-slate-500">Total Demand</p>
            <p className="mt-1 text-2xl font-bold text-slate-800">
              {totalDemand} m³
            </p>
          </div>

          <div className="rounded-lg bg-purple-50 p-4">
            <TrendingDown className="mb-2 text-purple-600" size={22} />
            <p className="text-sm text-slate-500">Water Shortage</p>
            <p className="mt-1 text-2xl font-bold text-slate-800">
              {hasData ? `${waterShortage} m³` : "No data"}
            </p>
          </div>
        </div>
      </div>

      {!hasData && (
        <div
          role="status"
          className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800"
        >
          No data is available for optimization yet. Enter at least one zone on
          the Data Input page first.
        </div>
      )}
      {hasData && !hasAvailableWater && (
        <div
          role="status"
          className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800"
        >
          Enter available water greater than zero on the Data Input page before
          estimating or running optimization.
        </div>
      )}

      {/* Algorithm cards */}
      <div>
        <h2 className="mb-3 font-semibold text-slate-800">
          Algorithms to Compare
        </h2>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {algorithms.map((algorithm) => {
            const Icon = algorithm.icon;

            return (
              <div
                key={algorithm.name}
                className={`rounded-xl border ${algorithm.border} bg-white p-5`}
              >
                <div className="flex items-center justify-between">
                  <div className={`rounded-lg p-3 ${algorithm.bg}`}>
                    <Icon size={24} className={algorithm.color} />
                  </div>

                  {status === "completed" &&
                  ((algorithm.name === "QAOA" && !results?.qaoa) ||
                    (algorithm.name === "VQE" && !results?.vqe)) ? (
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-500">
                      No result
                    </span>
                  ) : status === "completed" ? (
                    <span className="flex items-center gap-1 text-sm font-medium text-green-600">
                      <CheckCircle2 size={16} />
                      Completed
                    </span>
                  ) : status === "running" ? (
                    <span className="flex items-center gap-1 text-sm font-medium text-blue-600">
                      <Clock size={16} />
                      Running...
                    </span>
                  ) : (
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-500">
                      Ready
                    </span>
                  )}
                </div>

                <h3 className="mt-4 text-lg font-bold text-slate-800">
                  {algorithm.name}
                </h3>
                <p className="mt-1 text-sm text-slate-500">
                  {algorithm.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Quantum simulation settings */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="font-semibold text-slate-800">Quantum Simulation Settings</h2>
        <p className="mt-1 text-sm text-slate-500">
          Local QAOA/VQE is resource-intensive: runtime and memory grow
          exponentially with qubit count. Increasing the allocation unit lowers
          qubit count but reduces allocation precision.
        </p>
        <fieldset className="mt-5">
          <legend className="text-sm font-medium text-slate-700">
            Simulation Mode
          </legend>
          <div className="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-3">
            {([
              {
                value: "ideal",
                label: "Ideal",
                description: "Simulate without hardware noise.",
              },
              {
                value: "noisy",
                label: "Noisy",
                description: "Apply gate and readout noise.",
              },
              {
                value: "fake_device",
                label: "Fake Device",
                description:
                  "Simulate IBM Aachen: real error rates and qubit connections. Slower; best with up to 5–6 farms.",
              },
            ] as const).map((mode) => (
              <label
                key={mode.value}
                className={`flex cursor-pointer items-start gap-3 rounded-lg border p-4 text-sm transition-colors ${
                  settings.quantumMode === mode.value
                    ? "border-violet-400 bg-violet-50"
                    : "border-slate-200 bg-white"
                }`}
              >
                <input
                  type="radio"
                  name="quantumMode"
                  value={mode.value}
                  checked={settings.quantumMode === mode.value}
                  onChange={() =>
                    setSettings((current) => ({
                      ...current,
                      quantumMode: mode.value,
                    }))
                  }
                  className="mt-0.5 h-4 w-4 accent-violet-600"
                />
                <span>
                  <strong className="block text-slate-800">{mode.label}</strong>
                  <span className="mt-1 block text-slate-500">
                    {mode.description}
                  </span>
                </span>
              </label>
            ))}
          </div>
        </fieldset>

        <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-3">
          <label className="text-sm font-medium text-slate-700">
            Allocation Unit (m³)
            <NumberInput
              min="0.1"
              step="0.5"
              value={settings.allocationUnit}
              onValueChange={(value) =>
                setSettings((current) => ({ ...current, allocationUnit: value }))
              }
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label className="text-sm font-medium text-slate-700">
            Fairness Weight
            <NumberInput
              min="0"
              step="0.1"
              value={settings.fairnessWeight}
              onValueChange={(value) =>
                setSettings((current) => ({ ...current, fairnessWeight: value }))
              }
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label className="text-sm font-medium text-slate-700">
            QAOA Layers
            <NumberInput
              min="1"
              step="1"
              value={settings.qaoaReps}
              onValueChange={(value) =>
                setSettings((current) => ({ ...current, qaoaReps: value }))
              }
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label className="text-sm font-medium text-slate-700">
            Shots
            <NumberInput
              min="1"
              step="32"
              value={settings.shots}
              onValueChange={(value) =>
                setSettings((current) => ({ ...current, shots: value }))
              }
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label className="text-sm font-medium text-slate-700">
            Maximum Iterations
            <NumberInput
              min="1"
              step="1"
              value={settings.maxiter}
              onValueChange={(value) =>
                setSettings((current) => ({ ...current, maxiter: value }))
              }
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>

          <label className="text-sm font-medium text-slate-700">
            Random Seed
            <NumberInput
              min="0"
              step="1"
              value={settings.seed}
              onValueChange={(value) =>
                setSettings((current) => ({ ...current, seed: value }))
              }
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>
        </div>

        <label
          className={`mt-5 flex cursor-pointer items-start gap-3 rounded-lg border p-4 text-sm transition-colors ${
            settings.postProcess
              ? "border-violet-400 bg-violet-50"
              : "border-slate-200 bg-white"
          }`}
        >
          <input
            type="checkbox"
            checked={settings.postProcess}
            onChange={(event) =>
              setSettings((current) => ({
                ...current,
                postProcess: event.target.checked,
              }))
            }
            className="mt-0.5 h-4 w-4 accent-violet-600"
          />
          <span>
            <strong className="block text-slate-800">
              Classical post-processing
            </strong>
            <span className="mt-1 block text-slate-500">
              On: after QAOA/VQE, a classical step fills any unused water
              where it improves the score, so results usually match Simulated
              Annealing. Off: show only what the quantum circuit found (best
              of its shots), to compare QAOA, VQE and noise modes fairly.
            </span>
          </span>
        </label>
      </div>

      {/* Run comparison */}
      <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="font-semibold text-slate-800">Run Optimization</h2>
          <p className="mt-1 text-sm text-slate-500">
            Run QAOA, VQE, Greedy, and Simulated Annealing using the selected
            quantum simulation mode.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={handleReset}
            disabled={status === "running"}
            className="flex items-center justify-center gap-2 rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
          >
            <RotateCcw size={16} />
            Reset
          </button>

          <button
            onClick={handleRunOptimization}
            disabled={isRunning || !hasData || !hasAvailableWater}
            className="flex items-center justify-center gap-2 rounded-lg bg-cyan-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-cyan-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Play size={16} />
            {isRunning
              ? "Optimizing..."
              : hasData
                ? "Run Comparison"
                : "No Data to Compare"}
          </button>
        </div>
      </div>

      {isRunning && (
        <div
          role="status"
          className="rounded-lg border border-cyan-200 bg-cyan-50 p-4 text-sm text-cyan-800"
        >
          QAOA and VQE are running local quantum-circuit simulations. These can
          take a while for larger inputs.
        </div>
      )}

      {error && (
        <div className="mt-4 rounded-lg bg-red-50 p-4 text-red-600">
          {error}
        </div>
      )}

      {/* Results */}
      {results && (
        <div className="space-y-4">
          <div>
            <h2 className="text-lg font-bold text-slate-800">
              Comparison Results
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Measured results from this run; all methods use the same objective
              and input constraints.
            </p>
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
            <table className="w-full min-w-225 text-left text-sm">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-5 py-4 font-semibold">Metric</th>
                  {algorithmResults.map(([name]) => (
                    <th key={name} className="px-5 py-4 font-semibold">
                      {name}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100">
                {resultRows.map((row) => (
                  <tr key={row.label}>
                    <td className="px-5 py-4 font-medium text-slate-700">
                      {row.label}
                    </td>
                    {algorithmResults.map(([name, result]) => (
                      <td key={name} className="px-5 py-4">
                        {row.value(result)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
