from math import ceil, floor

from models.water_model import WaterInput

# Each farm/zone may use at most this many qubits.
MAX_QUBITS_PER_ZONE = 4
MAX_UNITS_PER_ZONE = 2 ** MAX_QUBITS_PER_ZONE - 1  # 15


def auto_allocation_unit(data: WaterInput) -> float:
    """Smallest whole-number unit so the largest farm fits in 15 units (4 qubits)."""
    max_demand = max(zone.demand for zone in data.zones)
    return float(max(1, ceil(max_demand / MAX_UNITS_PER_ZONE - 1e-9)))


def count_qubits(data: WaterInput, allocation_unit: float) -> int:
    """Qubits used by the QUBO: bounded-coefficient encoding, no slack (== constraint)."""
    total = 0
    for zone in data.zones:
        upper = floor(zone.demand / allocation_unit + 1e-9)
        if upper > 0:
            total += upper.bit_length()
    return total
