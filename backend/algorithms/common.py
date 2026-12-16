from math import floor

from models.water_model import AlgorithmResult, Allocation, MitigationResult, WaterInput

MAX_AER_THREADS = 2


def objective_value(
    data: WaterInput,
    allocations: list[float],
    fairness_weight: float = 1.0,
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


def fill_remaining_water(
    data: WaterInput,
    units: list[int],
    allocation_unit: float,
    fairness_weight: float,
) -> list[int]:
    """Classical post-processing for decoded quantum samples.

    Repeatedly adds one allocation unit to the zone that most improves the
    shared objective, while water and zone demand allow it. Stops when no
    single-unit addition improves the objective, so it never makes a sample
    worse.
    """
    available_units = floor(data.available_water / allocation_unit + 1e-9)
    bounds = [floor(zone.demand / allocation_unit + 1e-9) for zone in data.zones]
    units = list(units)
    current = objective_value(
        data, [u * allocation_unit for u in units], fairness_weight
    )
    while sum(units) < available_units:
        best_index, best_value = None, current
        for index, bound in enumerate(bounds):
            if units[index] >= bound:
                continue
            units[index] += 1
            value = objective_value(
                data, [u * allocation_unit for u in units], fairness_weight
            )
            units[index] -= 1
            if value < best_value - 1e-12:
                best_index, best_value = index, value
        if best_index is None:
            break
        units[best_index] += 1
        current = best_value
    return units


def is_feasible(data: WaterInput, allocations: list[float]) -> bool:
    return count_constraint_violations(data, allocations) == 0


def make_algorithm_result(
    data: WaterInput,
    allocations: list[float],
    algorithm: str,
    execution_time: float,
    fairness_weight: float = 1.0,
    mitigation: MitigationResult | None = None,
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
        mitigation=mitigation,
    )


def seed_quantum_randomness(seed: int) -> None:
    """Make QAOA/VQE runs repeatable for a given seed.

    Qiskit draws QAOA's random starting angles (qiskit_optimization) and
    SPSA's random steps (qiskit_algorithms) from global generators that
    ignore the simulator seed, so identical settings gave different results.
    """
    from qiskit_algorithms.utils import algorithm_globals as algorithms_globals
    from qiskit_optimization.utils import algorithm_globals as optimization_globals

    optimization_globals.random_seed = seed
    algorithms_globals.random_seed = seed


class QuantumDependencyError(RuntimeError):
    """Raised when Qiskit dependencies or compatible APIs are unavailable."""


def cobyla_maxiter(requested_maxiter: int, parameter_count: int) -> int:
    """Return a COBYLA budget that meets SciPy's initial simplex minimum."""
    return max(requested_maxiter, parameter_count + 2)


def spsa_maxiter(evaluation_budget: int) -> int:
    """Convert a circuit-evaluation budget into SPSA iterations.

    COBYLA (QAOA) spends 1 circuit evaluation per iteration, SPSA (VQE)
    spends 2 (cost at theta + c*delta and theta - c*delta). Halving keeps
    both algorithms on the same number of circuit runs.
    """
    return max(1, evaluation_budget // 2)
