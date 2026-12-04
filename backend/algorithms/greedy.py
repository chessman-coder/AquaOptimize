
from time import perf_counter

from algorithms.common import make_algorithm_result
from models.water_model import WaterInput


def run_greedy(
    data: WaterInput,
    fairness_weight: float = 0.5,
):
    start_time = perf_counter()

    remaining_water = data.available_water
    amounts = [0.0] * len(data.zones)

    # Sort zones by descending priority.
    # Original input order is preserved when priorities are equal.
    sorted_zones = sorted(
        enumerate(data.zones),
        key=lambda item: item[1].priority,
        reverse=True,
    )

    for index, zone in sorted_zones:
        maximum_allocation = zone.demand

        allocated = min(
            maximum_allocation,
            remaining_water,
        )

        amounts[index] = allocated
        remaining_water -= allocated

    execution_time = perf_counter() - start_time

    return make_algorithm_result(
        data=data,
        allocations=amounts,
        algorithm="Greedy",
        execution_time=execution_time,
        fairness_weight=fairness_weight,
    )
