from models.water_model import AlgorithmResult, Allocation, WaterInput

MAX_LOCAL_SIMULATION_QUBITS = 20
MAX_NOISY_SIMULATION_QUBITS = 18
MAX_AER_THREADS = 2


def ensure_local_simulation_is_safe(qubit_count: int, noisy: bool = False) -> None:
    """Reject local quantum simulations that are likely to exhaust resources."""
    if qubit_count > MAX_LOCAL_SIMULATION_QUBITS:
        raise ValueError(
            "Local quantum simulation is limited to "
            f"{MAX_LOCAL_SIMULATION_QUBITS} QUBO qubits to avoid excessive CPU use; "
            f"this input expands to {qubit_count} qubits. Turn off quantum simulation, "
            "reduce the number of zones, or increase the allocation unit."
        )
    if noisy and qubit_count > MAX_NOISY_SIMULATION_QUBITS:
        raise ValueError(
            "Noisy local simulation is limited to "
            f"{MAX_NOISY_SIMULATION_QUBITS} QUBO qubits for practical runtime; "
            f"this input expands to {qubit_count} qubits. Increase the allocation "
            "unit or reduce the number of zones, or choose Ideal mode."
        )


def objective_value(
    data: WaterInput,
    allocations: list[float],
    fairness_weight: float = 0.5,
) -> float:
    """Return the shared priority/fairness objective used by every algorithm."""
    rates = [
        amount / zone.demand
        for zone, amount in zip(data.zones, allocations)
    ]
    priority_reward = sum(
        zone.priority * rate
        for zone, rate in zip(data.zones, rates)
    )
    fairness_penalty = sum(
        (rates[i] - rates[j]) ** 2
        for i in range(len(rates))
        for j in range(i + 1, len(rates))
    )
    return -priority_reward + fairness_weight * fairness_penalty


def count_constraint_violations(
    data: WaterInput,
    allocations: list[float],
    tolerance: float = 1e-6,
) -> int:
    """Count violated per-zone and total-water constraints."""
    violations = abs(len(allocations) - len(data.zones))
    for zone, amount in zip(data.zones, allocations):
        violations += int(amount < -tolerance)
        violations += int(amount > zone.demand + tolerance)
    violations += int(sum(allocations) > data.available_water + tolerance)
    return violations


def is_feasible(data: WaterInput, allocations: list[float]) -> bool:
    return count_constraint_violations(data, allocations) == 0


def make_algorithm_result(
    data: WaterInput,
    allocations: list[float],
    algorithm: str,
    execution_time: float,
    fairness_weight: float = 0.5,
) -> AlgorithmResult:
    violations = count_constraint_violations(data, allocations)
    allocation_rows = []
    for zone, amount in zip(data.zones, allocations):
        unmet = max(zone.demand - amount, 0.0)
        allocation_rows.append(
            Allocation(
                zone=zone.zone,
                allocatedWater=round(amount, 2),
                unmetDemand=round(unmet, 2),
                fulfillmentRate=round(min(amount / zone.demand, 1.0), 4),
            )
        )

    total_allocated = sum(allocations)
    total_unmet = sum(max(zone.demand - amount, 0.0) for zone, amount in zip(data.zones, allocations))
    rates = [min(amount / zone.demand, 1.0) for zone, amount in zip(data.zones, allocations)]
    squared_rates = sum(rate**2 for rate in rates)
    fairness_score = (sum(rates) ** 2 / (len(rates) * squared_rates)) if squared_rates else 0.0

    return AlgorithmResult(
        algorithm=algorithm,
        executionTime=round(execution_time, 6),
        waterUtilization=round(total_allocated / data.available_water * 100, 2),
        unmetDemand=round(total_unmet, 2),
        fairnessScore=round(fairness_score, 4),
        objectiveValue=round(objective_value(data, allocations, fairness_weight), 6),
        constraintViolations=violations,
        allocations=allocation_rows,
    )


class QuantumDependencyError(RuntimeError):
    """Raised when Qiskit dependencies or compatible APIs are unavailable."""


def cobyla_maxiter(requested_maxiter: int, parameter_count: int) -> int:
    """Return a COBYLA budget that meets SciPy's initial simplex minimum."""
    return max(requested_maxiter, parameter_count + 2)
