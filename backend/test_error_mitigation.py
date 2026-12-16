import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.circuit.library import QAOAAnsatz
from qiskit.quantum_info import Operator
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator

from algorithms.error_mitigation import (
    calibrate_readout,
    extrapolate_to_zero,
    fold_two_qubit_gates,
    mitigate_counts,
    run_mitigation,
)
from algorithms.noise_model import NOISE_PROBABILITY, create_noise_model
from algorithms.qaoa import run_qaoa
from algorithms.vqe import run_vqe
from models.qubo_model import scale_qubo_for_quantum, water_qubo
from models.water_model import WaterInput


@pytest.fixture
def two_farms() -> WaterInput:
    return WaterInput.model_validate({
        "availableWater": 4,
        "zones": [
            {"zone": "A", "crop": "Rice", "demand": 3, "priority": 5},
            {"zone": "B", "crop": "Corn", "demand": 3, "priority": 3},
        ],
    })


def test_mitigate_counts_recovers_known_distribution():
    matrix = np.array([[0.95, 0.1], [0.05, 0.9]])  # [measured][prepared]
    truth = np.array([0.5, 0.1, 0.0, 0.4])  # 00, 01, 10, 11
    measured = np.kron(matrix, matrix) @ truth
    counts = {f"{i:02b}": round(p * 1e6) for i, p in enumerate(measured)}

    corrected = mitigate_counts(counts, np.array([matrix, matrix]))

    assert [corrected[f"{i:02b}"] for i in range(4)] == pytest.approx(truth, abs=1e-4)


def test_calibration_excludes_x_gate_error():
    circuit = QuantumCircuit(2)
    circuit.measure_all()
    backend = AerSimulator(noise_model=create_noise_model())
    p = NOISE_PROBABILITY

    matrices = calibrate_readout(backend, circuit, shots=100_000)

    for matrix in matrices:
        assert matrix == pytest.approx(
            np.array([[1 - p, p], [p, 1 - p]]), abs=0.005
        )


def test_mitigated_distribution_is_valid():
    matrix = np.array([[0.8, 0.2], [0.2, 0.8]])
    # Less "1" than readout error alone produces, so inversion goes negative.
    corrected = mitigate_counts({"0": 99, "1": 1}, np.array([matrix]))
    assert min(corrected.values()) >= 0
    assert sum(corrected.values()) == pytest.approx(1)


@pytest.mark.parametrize("factor", [1, 3, 5])
def test_folding_adds_gates_but_not_meaning(factor):
    circuit = QuantumCircuit(2)
    circuit.h(0)
    circuit.cx(0, 1)
    circuit.rx(0.3, 1)
    circuit.cz(0, 1)

    folded = fold_two_qubit_gates(circuit, factor)

    assert folded.count_ops()["cx"] == factor
    assert folded.count_ops()["cz"] == factor
    assert folded.count_ops()["rx"] == 1
    assert Operator(folded).equiv(Operator(circuit))


def test_folding_rejects_unsupported_input():
    circuit = QuantumCircuit(2)
    circuit.rzz(0.3, 0, 1)
    with pytest.raises(ValueError, match="rzz"):
        fold_two_qubit_gates(circuit, 3)
    with pytest.raises(ValueError, match="odd"):
        fold_two_qubit_gates(circuit, 2)


def test_extrapolation_is_exact_on_linear_data():
    assert extrapolate_to_zero([1, 3, 5], [1.8, 1.4, 1.0]) == pytest.approx(2.0)


def test_mitigation_reduces_average_error(two_farms):
    _, qubo, _ = water_qubo(two_farms, 1, 1)
    operator, _ = scale_qubo_for_quantum(qubo).to_ising()
    ansatz = QAOAAnsatz(operator, reps=1)
    ansatz.measure_all()
    backend = AerSimulator(method="statevector", noise_model=create_noise_model())
    pass_manager = generate_preset_pass_manager(backend=backend, optimization_level=1)

    raw_errors, mitigated_errors = [], []
    angles = np.random.default_rng(0).uniform(0, np.pi, (12, 2))
    for seed, point in enumerate(angles):
        cost = run_mitigation(
            backend, pass_manager, ansatz.assign_parameters(point),
            operator, lambda bits: True, seed=seed,
        ).expected_cost
        raw_errors.append(abs(cost.raw - cost.ideal))
        mitigated_errors.append(abs(cost.mitigated - cost.ideal))

    # Averaged on purpose: a single run can get worse.
    assert np.mean(mitigated_errors) < np.mean(raw_errors)


@pytest.mark.parametrize("algorithm", [run_qaoa, run_vqe])
@pytest.mark.parametrize("mode", ["noisy", "fake_device"])
def test_mitigation_reports_metrics_without_changing_allocation(
    two_farms, algorithm, mode
):
    settings = dict(
        allocation_unit=1, shots=256, maxiter=4, seed=7, quantum_mode=mode
    )
    plain = algorithm(two_farms, **settings)
    mitigated = algorithm(two_farms, error_mitigation=True, **settings)

    assert plain.mitigation is None
    assert mitigated.allocations == plain.allocations
    assert 0 <= mitigated.mitigation.feasible_probability.mitigated <= 1
    assert mitigated.mitigation.mitigation_time > 0


@pytest.mark.parametrize("algorithm", [run_qaoa, run_vqe])
def test_ideal_mode_skips_mitigation(two_farms, algorithm):
    result = algorithm(
        two_farms, allocation_unit=1, shots=128, maxiter=2, error_mitigation=True
    )
    assert result.mitigation is None
