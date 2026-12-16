import type { OptimizationSettings } from "../types/optimization";

export const SHOTS = 1024;
export const TRAINING_BUDGET_MIN = 10;
export const TRAINING_BUDGET_MAX = 100;

export const clampTrainingBudget = (value: number) =>
  Math.min(TRAINING_BUDGET_MAX, Math.max(TRAINING_BUDGET_MIN, Math.round(value)));

export const DEFAULT_OPTIMIZATION_SETTINGS: OptimizationSettings = {
  fairnessWeight: 1,
  qaoaReps: 1,
  shots: SHOTS,
  maxiter: 30,
  seed: 42,
  quantumMode: "ideal",
  errorMitigation: false,
};
