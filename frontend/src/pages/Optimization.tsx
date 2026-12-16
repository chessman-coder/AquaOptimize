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
import {
  runOptimization,
  type AlgorithmKey,
} from "../services/optimizationService";
import NumberInput from "../components/NumberInput";
import { useWater } from "../context/WaterContext";
import {
  DEFAULT_OPTIMIZATION_SETTINGS,
  SHOTS,
  TRAINING_BUDGET_MAX,
  TRAINING_BUDGET_MIN,
  clampTrainingBudget,
} from "../constants/optimization";
import { getApiErrorMessage } from "../services/api";
import type { AlgorithmResult, ComparisonResult } from "../types/optimization";

type AlgorithmStatus = "ready" | "running" | "completed";

export default function Optimization() {
  const [error, setError] = useState<string | null>(null);
  // Algorithms finished in the current run (they run one after another).
  const [doneKeys, setDoneKeys] = useState<AlgorithmKey[]>([]);
  const [currentKey, setCurrentKey] = useState<AlgorithmKey | null>(null);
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

    setDoneKeys([]);

    const request = {
      availableWater: waterInput.availableWater,
      zones: waterInput.zones.map(({ zone, crop, demand, priority }) => ({
        zone,
        crop,
        demand,
        priority,
      })),
      ...settings,
      shots: SHOTS,
      maxiter: clampTrainingBudget(settings.maxiter),
    };
    const order: AlgorithmKey[] = ["qaoa", "vqe", "greedy", "simulatedAnnealing"];
    let combined: Partial<ComparisonResult> = {};

    try {
      for (const key of order) {
        setCurrentKey(key);
        const result = await runOptimization({ ...request, algorithm: key });
        combined = { ...combined, ...result };
        setDoneKeys((keys) => [...keys, key]);
      }
      setResults(combined as ComparisonResult);
    } catch (err) {
      setError(getApiErrorMessage(err, "Optimization failed."));
    } finally {
      setCurrentKey(null);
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
      key: "qaoa" as AlgorithmKey,
      name: "QAOA",
      description: "Quantum Approximate Optimization Algorithm",
      icon: Zap,
      color: "text-purple-600",
      bg: "bg-purple-50",
      border: "border-purple-200",
    },
    {
      key: "vqe" as AlgorithmKey,
      name: "VQE",
      description: "Variational Quantum Eigensolver on the shared QUBO",
      icon: Cpu,
      color: "text-violet-600",
      bg: "bg-violet-50",
      border: "border-violet-200",
    },
    {
      key: "greedy" as AlgorithmKey,
      name: "Greedy",
      description: "Priority-based allocation algorithm",
      icon: TrendingDown,
      color: "text-blue-600",
      bg: "bg-blue-50",
      border: "border-blue-200",
    },
    {
      key: "simulatedAnnealing" as AlgorithmKey,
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

  const mitigationRows = algorithmResults.flatMap(([name, result]) =>
    result.mitigation
      ? [
          {
            name,
            metric: "Expected cost",
            values: result.mitigation.expectedCost,
            format: (value: number) => value.toFixed(4),
          },
          {
            name,
            metric: "Feasible probability",
            values: result.mitigation.feasibleProbability,
            format: (value: number) => `${(value * 100).toFixed(1)}%`,
          },
        ]
      : [],
  );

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
            const cardStatus: "ready" | "running" | "waiting" | "completed" =
              status === "completed" || doneKeys.includes(algorithm.key)
                ? "completed"
                : status === "running"
                  ? currentKey === algorithm.key
                    ? "running"
                    : "waiting"
                  : "ready";

            return (
              <div
                key={algorithm.name}
                className={`rounded-xl border ${algorithm.border} bg-white p-5`}
              >
                <div className="flex items-center justify-between">
                  <div className={`rounded-lg p-3 ${algorithm.bg}`}>
                    <Icon size={24} className={algorithm.color} />
                  </div>

                  {cardStatus === "completed" ? (
                    <span className="flex items-center gap-1 text-sm font-medium text-green-600">
                      <CheckCircle2 size={16} />
                      Completed
                    </span>
                  ) : cardStatus === "running" ? (
                    <span className="flex items-center gap-1 text-sm font-medium text-blue-600">
                      <Clock size={16} />
                      Running...
                    </span>
                  ) : cardStatus === "waiting" ? (
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-500">
                      Waiting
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
          exponentially with qubit count.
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
                description: "IBM Aachen",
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

        <label
          className={`mt-4 flex items-start gap-3 rounded-lg border border-slate-200 p-4 text-sm ${
            settings.quantumMode === "ideal"
              ? "cursor-not-allowed opacity-60"
              : "cursor-pointer"
          }`}
        >
          <input
            type="checkbox"
            checked={settings.quantumMode !== "ideal" && settings.errorMitigation}
            disabled={settings.quantumMode === "ideal"}
            onChange={(event) => {
              const { checked } = event.target;
              setSettings((current) => ({ ...current, errorMitigation: checked }));
            }}
            className="mt-0.5 h-4 w-4 accent-violet-600"
          />
          <span>
            <strong className="block text-slate-800">Error Mitigation</strong>
            <span className="mt-1 block text-slate-500">
              {settings.quantumMode === "ideal"
                ? "Not needed in Ideal mode: there is no noise to correct."
                : "Usually makes circuit metrics more accurate, mainly for QAOA. Does not change the allocation. Takes longer."}
            </span>
          </span>
        </label>

        <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-3">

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
            Training Budget ({SHOTS} shots)
            <NumberInput
              min={TRAINING_BUDGET_MIN}
              max={TRAINING_BUDGET_MAX}
              step="1"
              value={settings.maxiter}
              onValueChange={(value) =>
                setSettings((current) => ({ ...current, maxiter: value }))
              }
              onBlur={() =>
                setSettings((current) => ({
                  ...current,
                  maxiter: clampTrainingBudget(current.maxiter),
                }))
              }
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
            />
            <span className="mt-1 block text-xs font-normal text-slate-500">
              {TRAINING_BUDGET_MIN}–{TRAINING_BUDGET_MAX} iterations
            </span>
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

          {mitigationRows.length > 0 && (
            <>
              <div>
                <h2 className="text-lg font-bold text-slate-800">
                  Error Mitigation
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Averages over all shots of the trained circuit. Closer to
                  Ideal is better; the allocations above are not affected.
                </p>
              </div>

              <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-600">
                    <tr>
                      {["Algorithm", "Metric", "Unmitigated", "Mitigated", "Ideal"].map(
                        (heading) => (
                          <th key={heading} className="px-5 py-4 font-semibold">
                            {heading}
                          </th>
                        ),
                      )}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {mitigationRows.map((row) => (
                      <tr key={`${row.name}-${row.metric}`}>
                        <td className="px-5 py-4 font-medium text-slate-700">
                          {row.name}
                        </td>
                        <td className="px-5 py-4">{row.metric}</td>
                        <td className="px-5 py-4">{row.format(row.values.raw)}</td>
                        <td className="px-5 py-4">
                          {row.format(row.values.mitigated)}
                        </td>
                        <td className="px-5 py-4">{row.format(row.values.ideal)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
