
from math import exp, floor, isfinite
from random import Random
from time import perf_counter

from algorithms.common import (
    is_feasible,
    make_algorithm_result,
    objective_value,
)
from models.water_model import WaterInput, AlgorithmResult


def run_simulated_annealing(
    data: WaterInput,
    allocation_unit: float = 5.0,
    fairness_weight: float = 1.0,
    seed: int = 42,
    steps: int = 2000,
) -> AlgorithmResult:
    """
    Classical Simulated Annealing using the shared
    priority/fairness objective and discretized allocations.
    """

    if not isfinite(allocation_unit) or allocation_unit <= 0:
        raise ValueError("Allocation unit must be positive and finite.")

    if not isfinite(fairness_weight) or fairness_weight < 0:
        raise ValueError("Fairness weight must be non-negative and finite.")

    if seed < 0 or steps < 1:
        raise ValueError(
            "Seed must be non-negative and steps must be positive."
        )

    if not data.zones:
        raise ValueError("At least one irrigation zone is required.")

    start = perf_counter()
    rng = Random(seed)

    # Convert each zone's maximum allocation into discrete units.
    zone_bounds = [
        floor(zone.demand / allocation_unit)
        for zone in data.zones
    ]

    # Convert available water into discrete units.
    available_units = floor(
        data.available_water / allocation_unit
    )

    # Start with zero allocation.
    state = [0] * len(data.zones)

    def amounts(units: list[int]) -> list[float]:
        return [
            count * allocation_unit
            for count in units
        ]

    current_score = objective_value(
        data,
        amounts(state),
        fairness_weight,
    )

    best_state = state[:]
    best_score = current_score

    for step in range(steps):

        candidate = state[:]

        # Randomly select a zone.
        index = rng.randrange(len(candidate))

        # Increase or decrease its allocation by one unit.
        candidate[index] = max(
            0,
            min(
                zone_bounds[index],
                candidate[index] + rng.choice((-1, 1)),
            ),
        )

        # Reject allocations exceeding available water.
        if sum(candidate) > available_units:
            continue

        candidate_amounts = amounts(candidate)

        candidate_score = objective_value(
            data,
            candidate_amounts,
            fairness_weight,
        )

        # Linear cooling schedule.
        temperature = max(
            0.001,
            2.0 * (1.0 - step / steps),
        )

        delta = candidate_score - current_score

        # Metropolis acceptance rule.
        if (
            delta <= 0
            or rng.random() < exp(-delta / temperature)
        ):
            state = candidate
            current_score = candidate_score

        # Preserve the best solution found.
        if current_score < best_score:
            best_state = state[:]
            best_score = current_score

    best_amounts = amounts(best_state)

    if not is_feasible(data, best_amounts):
        raise RuntimeError(
            "Simulated Annealing produced an infeasible allocation."
        )

    return make_algorithm_result(
        data=data,
        allocations=best_amounts,
        algorithm="Simulated Annealing",
        execution_time=perf_counter() - start,
        fairness_weight=fairness_weight,
    )
