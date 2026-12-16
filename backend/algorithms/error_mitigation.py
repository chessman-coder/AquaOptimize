"""Error mitigation for the trained QAOA/VQE circuit.

Two methods are combined:
1. Readout mitigation: measure how often each qubit is misread, then invert it.
2. Zero-noise extrapolation (ZNE): run with 1x, 3x and 5x two-qubit gate
   noise and extrapolate the measured averages back to zero noise.

Mitigation corrects averages and probabilities. It cannot create a better
sample, so it never changes the reported water allocation.
"""

from time import perf_counter
from typing import Callable, Sequence

import numpy as np
from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator

from algorithms.common import MAX_AER_THREADS
from models.water_model import MitigatedMetric, MitigationResult

NOISE_FACTORS = (1, 3, 5)
MITIGATION_SHOTS = 2048
CALIBRATION_SHOTS = 8192
# Applying one of these twice does nothing, so G -> G G G only adds noise.
SELF_INVERSE_GATES = {"cx", "cz", "ecr", "swap"}


def _run_counts(backend, circuit, shots: int, seed: int) -> dict[str, int]:
    counts = backend.run(circuit, shots=shots, seed_simulator=seed).result().get_counts()
    return {key.replace(" ", ""): value for key, value in counts.items()}


def _to_bits(bitstrings: Sequence[str]) -> np.ndarray:
    """One row per bitstring; column k is classical bit k (Qiskit prints it last)."""
    return np.array([[int(bit) for bit in reversed(text)] for text in bitstrings])


def calibrate_readout(
    backend, isa_circuit, shots: int = CALIBRATION_SHOTS, seed: int = 42
) -> np.ndarray:
    """Return matrices[k][measured][prepared] for every classical bit k.

    Reuses the circuit's own measurements, so the same physical qubits are
    calibrated. State 1 is prepared with an X gate, which is noisy itself.
    Using 1 and 3 X gates and extrapolating to 0 removes that gate error;
    otherwise it would be mistaken for readout error and over-corrected.
    """
    measurements = [
        item for item in isa_circuit.data if item.operation.name == "measure"
    ]

    def probability_of_one(x_gates: int) -> np.ndarray:
        circuit = isa_circuit.copy_empty_like()
        circuit.global_phase = 0
        for item in measurements:
            for _ in range(x_gates):
                circuit.x(item.qubits[0])
        for item in measurements:
            circuit.append(item.operation, item.qubits, item.clbits)
        counts = _run_counts(backend, circuit, shots, seed)
        weights = np.array(list(counts.values())) / sum(counts.values())
        return weights @ _to_bits(list(counts))

    one_given_zero = probability_of_one(0)
    one_given_one = np.clip(
        1.5 * probability_of_one(1) - 0.5 * probability_of_one(3), 0, 1
    )
    return np.array([
        [[1 - p0, 1 - p1], [p0, p1]]
        for p0, p1 in zip(one_given_zero, one_given_one)
    ])


def _nearest_distribution(values: np.ndarray) -> np.ndarray:
    """Closest non-negative vector that sums to 1 (inversion can go negative)."""
    ordered = np.sort(values)[::-1]
    thresholds = (np.cumsum(ordered) - 1) / np.arange(1, len(ordered) + 1)
    last = np.nonzero(ordered > thresholds)[0][-1]
    return np.maximum(values - thresholds[last], 0)


def mitigate_counts(
    counts: dict[str, int], matrices: np.ndarray
) -> dict[str, float]:
    """Undo readout errors and return corrected probabilities.

    Solved only over the observed bitstrings (at most one per shot), so the
    full 2^n x 2^n matrix is never built.
    """
    bitstrings = list(counts)
    measured = np.array(list(counts.values()), dtype=float)
    measured /= measured.sum()
    bits = _to_bits(bitstrings)

    assignment = np.ones((len(bitstrings), len(bitstrings)))
    for k, matrix in enumerate(matrices):
        assignment *= matrix[bits[:, k][:, None], bits[:, k][None, :]]
    assignment /= assignment.sum(axis=0)

    corrected = np.linalg.lstsq(assignment, measured, rcond=None)[0]
    return dict(zip(bitstrings, _nearest_distribution(corrected).tolist()))


def fold_two_qubit_gates(isa_circuit, factor: int):
    """Repeat every two-qubit gate `factor` times (odd) to amplify its noise.

    Do not transpile the result: the compiler would cancel the repeats.
    """
    if factor < 1 or factor % 2 == 0:
        raise ValueError("Noise factor must be a positive odd number.")

    folded = isa_circuit.copy_empty_like()
    for item in isa_circuit.data:
        name = item.operation.name
        repeats = 1
        if name != "barrier" and len(item.qubits) > 1:
            if name not in SELF_INVERSE_GATES:
                raise ValueError(f"Cannot fold two-qubit gate '{name}'.")
            repeats = factor
        for _ in range(repeats):
            folded.append(item.operation, item.qubits, item.clbits)
    return folded


def extrapolate_to_zero(factors: Sequence[float], values: Sequence[float]) -> float:
    """Fit a straight line through (noise factor, value) and read it at 0."""
    return float(np.polyfit(factors, values, 1)[1])


def run_mitigation(
    backend,
    pass_manager,
    circuit: QuantumCircuit,
    operator,
    is_feasible_bits: Callable[[list[int]], bool],
    seed: int = 42,
) -> MitigationResult:
    """Measure the trained circuit with and without error mitigation.

    `circuit` has its parameters bound and ends with measure_all().
    `operator` is the diagonal Ising cost on the circuit's logical qubits.
    """
    start = perf_counter()
    z_mask = operator.paulis.z.astype(int)
    coefficients = operator.coeffs.real
    feasible_cache: dict[str, bool] = {}

    def metrics(distribution: dict[str, float]) -> tuple[float, float]:
        """Return (expected cost, feasible probability)."""
        bits = _to_bits(list(distribution))
        weights = np.array(list(distribution.values()), dtype=float)
        weights /= weights.sum()
        costs = (1 - 2 * ((bits @ z_mask.T) % 2)) @ coefficients
        for text, row in zip(distribution, bits):
            if text not in feasible_cache:
                feasible_cache[text] = is_feasible_bits(row.tolist())
        feasible = np.array([feasible_cache[text] for text in distribution])
        return float(weights @ costs), float(weights @ feasible)

    isa_circuit = pass_manager.run(circuit)
    matrices = calibrate_readout(backend, isa_circuit, seed=seed)

    raw = None
    corrected = []
    for index, factor in enumerate(NOISE_FACTORS):
        counts = _run_counts(
            backend,
            fold_two_qubit_gates(isa_circuit, factor),
            MITIGATION_SHOTS,
            seed + index,
        )
        if raw is None:  # factor 1: the circuit exactly as trained
            raw = metrics(counts)
        corrected.append(metrics(mitigate_counts(counts, matrices)))

    cost = extrapolate_to_zero(NOISE_FACTORS, [item[0] for item in corrected])
    probability = extrapolate_to_zero(NOISE_FACTORS, [item[1] for item in corrected])

    # Noiseless run, only as a reference to judge the mitigation.
    ideal_backend = AerSimulator(max_parallel_threads=MAX_AER_THREADS)
    ideal_circuit = generate_preset_pass_manager(
        backend=ideal_backend, optimization_level=1
    ).run(circuit)
    ideal = metrics(
        _run_counts(ideal_backend, ideal_circuit, CALIBRATION_SHOTS, seed)
    )

    return MitigationResult(
        expectedCost=MitigatedMetric(
            raw=round(raw[0], 6), mitigated=round(cost, 6), ideal=round(ideal[0], 6)
        ),
        feasibleProbability=MitigatedMetric(
            raw=round(raw[1], 6),
            mitigated=round(min(max(probability, 0.0), 1.0), 6),
            ideal=round(ideal[1], 6),
        ),
        mitigationTime=round(perf_counter() - start, 6),
    )
