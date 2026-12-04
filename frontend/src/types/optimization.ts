export interface Allocation {
    zone: string;
    allocatedWater: number;
    unmetDemand: number;
    fulfillmentRate: number;
}

export interface AlgorithmResult {
    algorithm: "QAOA" | "VQE" | "Greedy" | "Simulated Annealing";
    executionTime: number;
    waterUtilization: number;
    unmetDemand: number;
    fairnessScore: number;
    objectiveValue: number;
    allocations: Allocation[];
}

export interface ComparisonResult {
    qaoa?: AlgorithmResult;
    vqe?: AlgorithmResult;
    greedy: AlgorithmResult;
    simulatedAnnealing: AlgorithmResult;
}

export type QuantumMode = "ideal" | "noisy" | "fake_device";

export interface OptimizationSettings {
    allocationUnit: number;
    fairnessWeight: number;
    qaoaReps: number;
    shots: number;
    maxiter: number;
    seed: number;
    quantumMode: QuantumMode;
    // Off: QAOA/VQE show only what the quantum circuit found.
    postProcess: boolean;
}

export interface QubitEstimate {
    qubitCount: number;
}
