import type { OptimizationSettings } from "../types/optimization";

export const DEFAULT_OPTIMIZATION_SETTINGS: OptimizationSettings = {
  allocationUnit: 5,
  fairnessWeight: 1,
  qaoaReps: 1,
  shots: 32,
  maxiter: 1,
  seed: 42,
  quantumMode: "ideal",
  postProcess: true,
};
