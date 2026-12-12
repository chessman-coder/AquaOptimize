import { api } from "./api";
import type { WaterInputRequest } from "../types/water";
import type {
  ComparisonResult,
  OptimizationSettings,
  QubitEstimate,
} from "../types/optimization";

interface OptimizationApiResponse {
  success: boolean;
  message: string;
  results: ComparisonResult;
}

export async function estimateQubits(
  data: WaterInputRequest & OptimizationSettings
): Promise<QubitEstimate> {
  const response = await api.post<QubitEstimate>("/api/optimization/estimate", data);

  return response.data;
}

export type AlgorithmKey = "qaoa" | "vqe" | "greedy" | "simulatedAnnealing";

export async function runOptimization(
  data: WaterInputRequest & OptimizationSettings & { algorithm?: AlgorithmKey }
): Promise<Partial<ComparisonResult>> {
  const response = await api.post<OptimizationApiResponse>(
    "/api/optimization/run",
    data,
  );

  if (!response.data.success) {
    throw new Error(response.data.message || "Optimization failed.");
  }

  return response.data.results;
}

