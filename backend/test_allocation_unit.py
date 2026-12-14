import pytest

from models.allocation_unit import auto_allocation_unit, count_qubits
from models.qubo_model import water_qubo
from models.water_model import WaterInput


def make_data(demands, water=100):
    return WaterInput(
        availableWater=water,
        zones=[
            {"zone": f"Z{i}", "crop": "Rice", "demand": d, "priority": 1}
            for i, d in enumerate(demands)
        ],
    )


@pytest.mark.parametrize(
    "demands, expected",
    [([150, 80], 10), ([151, 20], 11), ([120, 80, 45], 8), ([10, 5], 1)],
)
def test_auto_unit(demands, expected):
    assert auto_allocation_unit(make_data(demands)) == expected


@pytest.mark.parametrize("demands", [[150, 80, 45], [151, 20], [33, 7, 90, 12]])
def test_each_zone_at_most_4_qubits_and_matches_qubo(demands):
    data = make_data(demands, water=sum(demands) / 2)
    unit = auto_allocation_unit(data)
    for d in demands:
        assert count_qubits(make_data([d]), unit) <= 4
    _, qubo, _ = water_qubo(data, allocation_unit=unit)
    assert count_qubits(data, unit) == qubo.get_num_vars()
