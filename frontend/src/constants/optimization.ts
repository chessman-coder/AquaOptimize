import type { OptimizationSettings } from "../types/optimization";

export const DEFAULT_OPTIMIZATION_SETTINGS: OptimizationSettings = {
  allocationUnit: 5,
  fairnessWeight: 1,
  qaoaReps: 1,
  shots: 512,
  maxiter: 30,
  seed: 42,
  quantumMode: "ideal",
};
