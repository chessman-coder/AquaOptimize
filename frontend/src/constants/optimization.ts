import type { OptimizationSettings } from "../types/optimization";

export const SHOTS = 1024;
export const TRAINING_BUDGET_MIN = 10;
export const TRAINING_BUDGET_MAX = 100;

export const clampTrainingBudget = (value: number) =>
  Math.min(TRAINING_BUDGET_MAX, Math.max(TRAINING_BUDGET_MIN, Math.round(value)));

// Each farm uses at most 4 qubits, i.e. at most 2^4 - 1 = 15 units.
export const MAX_UNITS_PER_ZONE = 15;

// Same formula as backend/models/allocation_unit.py.
export const autoAllocationUnit = (demands: number[]) =>
  Math.max(1, Math.ceil(Math.max(0, ...demands) / MAX_UNITS_PER_ZONE - 1e-9));

export const DEFAULT_OPTIMIZATION_SETTINGS: OptimizationSettings = {
  fairnessWeight: 1,
  qaoaReps: 1,
  shots: SHOTS,
  maxiter: 30,
  seed: 42,
  quantumMode: "ideal",
};
