from statistics import mean, stdev

from models.water_model import (
    EvaluationAlgorithmSummary,
    EvaluationRunResult,
    MetricSummary,
    WaterInput,
)
from services.optimization_service import run_comparison


def run_evaluation(
    data: WaterInput,
    allocation_unit: float = 5.0,
    fairness_weight: float = 1.0,
    number_of_runs: int = 5,
    qaoa_reps: int = 1,
    shots: int = 1024,
    maxiter: int = 30,
    seed: int = 42,
) -> list[EvaluationAlgorithmSummary]:
    if allocation_unit <= 0 or fairness_weight < 0 or number_of_runs < 1:
        raise ValueError(
            "Allocation unit must be positive, fairness weight non-negative, "
            "and number of runs at least 1."
        )
    if qaoa_reps < 1 or shots < 1 or maxiter < 1 or seed < 0:
        raise ValueError("QAOA reps, shots, and maxiter must be positive; seed must be non-negative.")

    grouped: dict[str, list[EvaluationRunResult]] = {
        "QAOA": [],
        "VQE": [],
        "Greedy": [],
        "Simulated Annealing": [],
    }
    field_map = {
        "objectiveValue": "objective_value",
        "unmetDemand": "unmet_demand",
        "waterUtilization": "water_utilization",
        "fairnessScore": "fairness_score",
        "executionTime": "execution_time",
        "constraintViolations": "constraint_violations",
        "successRate": "success_rate",
    }

    for run_index in range(number_of_runs):
        results = run_comparison(
            data=data,
            allocation_unit=allocation_unit,
            fairness_weight=fairness_weight,
            qaoa_reps=qaoa_reps,
            shots=shots,
            maxiter=maxiter,
            seed=seed + run_index,
            quantum_mode="ideal",
        )
        for result in results.values():
            run_payload = result.model_dump(by_alias=True)
            run_payload["successRate"] = float(result.constraint_violations == 0)
            grouped[result.algorithm].append(
                EvaluationRunResult.model_validate(run_payload)
            )

    summaries = []
    for algorithm_name, runs in grouped.items():
        metrics = {}
        for wire_name, attribute in field_map.items():
            values = [getattr(run, attribute) for run in runs]
            metrics[wire_name] = MetricSummary(
                mean=mean(values),
                minimum=min(values),
                maximum=max(values),
                standardDeviation=stdev(values) if len(values) > 1 else 0.0,
            )
        summaries.append(
            EvaluationAlgorithmSummary(
                algorithm=algorithm_name,
                runs=runs,
                **metrics,
            )
        )
    return summaries