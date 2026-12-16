export interface Allocation {
    zone: string;
    allocatedWater: number;
    unmetDemand: number;
    fulfillmentRate: number;
}

export interface MitigatedMetric {
    raw: number;
    mitigated: number;
    ideal: number;
}

export interface MitigationResult {
    expectedCost: MitigatedMetric;
    feasibleProbability: MitigatedMetric;
    mitigationTime: number;
}

export interface AlgorithmResult {
    algorithm: "QAOA" | "VQE" | "Greedy" | "Simulated Annealing";
    executionTime: number;
    waterUtilization: number;
    unmetDemand: number;
    fairnessScore: number;
    objectiveValue: number;
    allocations: Allocation[];
    mitigation?: MitigationResult | null;
}

export interface ComparisonResult {
    qaoa?: AlgorithmResult;
    vqe?: AlgorithmResult;
    greedy: AlgorithmResult;
    simulatedAnnealing: AlgorithmResult;
}

export type QuantumMode = "ideal" | "noisy" | "fake_device";

export interface OptimizationSettings {
    fairnessWeight: number;
    qaoaReps: number;
    shots: number;
    maxiter: number;
    seed: number;
    quantumMode: QuantumMode;
    errorMitigation: boolean;
}

export interface QubitEstimate {
    qubitCount: number;
    allocationUnit: number;
}
