import pytest

from algorithms.common import (
    MAX_LOCAL_SIMULATION_QUBITS,
    MAX_NOISY_SIMULATION_QUBITS,
    cobyla_maxiter,
    count_constraint_violations,
)
from algorithms.greedy import run_greedy
from algorithms.qaoa import run_qaoa
from algorithms.simulated_annealing import run_simulated_annealing
from algorithms.noise_model import (
    NOISE_PROBABILITY,
    SINGLE_QUBIT_GATES,
    TWO_QUBIT_GATES,
    create_noise_model,
)
from algorithms.common import objective_value
from models.qubo_model import water_qubo
from algorithms.vqe import run_vqe
from models.water_model import WaterInput
from services.evaluation_service import run_evaluation
from services.optimization_service import run_comparison


@pytest.fixture
def small_data() -> WaterInput:
    return WaterInput.model_validate(
        {
            "availableWater": 1,
            "zones": [
                {
                    "zone": "North",
                    "crop": "Rice",
                    "demand": 2,
                    "priority": 3,
                }
            ],
        }
    )


@pytest.mark.parametrize(
    ("algorithm", "kwargs"),
    [
        (run_qaoa, {"reps": 1, "shots": 128, "maxiter": 1}),
        (run_vqe, {"shots": 128, "maxiter": 1}),
        (run_greedy, {}),
        (run_simulated_annealing, {"steps": 250}),
    ],
)
def test_algorithms_return_valid_results(small_data, algorithm, kwargs):
    if algorithm is run_greedy:
        result = algorithm(small_data, fairness_weight=0.5)
    else:
        result = algorithm(
            small_data,
            allocation_unit=1,
            fairness_weight=0.5,
            seed=7,
            **kwargs,
        )

    amounts = [row.allocated_water for row in result.allocations]
    assert result.constraint_violations == 0
    assert count_constraint_violations(small_data, amounts) == 0
    assert sum(amounts) <= small_data.available_water
    assert 0 <= amounts[0] <= min(
        small_data.zones[0].demand,
    )
    assert result.objective_value <= 0
    assert result.execution_time >= 0


def test_constraint_validation_counts_each_violation():
    data = WaterInput.model_validate(
        {
            "availableWater": 6,
            "zones": [
                {"zone": "A", "crop": "Rice", "demand": 5, "priority": 1},
                {"zone": "B", "crop": "Corn", "demand": 4, "priority": 1},
            ],
        }
    )

    assert count_constraint_violations(data, [4, 5]) == 3
    assert count_constraint_violations(data, [-1, 2]) == 1
    assert count_constraint_violations(data, [3, 4]) == 1


def test_greedy_preserves_input_zone_order(small_data):
    result = run_greedy(small_data)
    assert [row.zone for row in result.allocations] == [zone.zone for zone in small_data.zones]


def test_qubo_and_shared_objective_agree(small_data):
    original_problem, _, _ = water_qubo(small_data, allocation_unit=1, fairness_weight=0.5)
    assert original_problem.objective.evaluate([1]) == pytest.approx(
        objective_value(small_data, [1], fairness_weight=0.5)
    )


def test_noise_model_has_single_two_qubit_and_readout_errors():
    noise_model = create_noise_model()
    noisy_instructions = set(noise_model.noise_instructions)
    serialized_errors = noise_model.to_dict()["errors"]

    assert NOISE_PROBABILITY == 0.05
    assert any(error["type"] == "qerror" for error in serialized_errors)
    assert any(error["type"] == "roerror" for error in serialized_errors)
    assert set(SINGLE_QUBIT_GATES).issubset(noisy_instructions)
    assert set(TWO_QUBIT_GATES).issubset(noisy_instructions)

    readout_error = next(error for error in serialized_errors if error["type"] == "roerror")
    assert readout_error["type"] == "roerror"
    assert readout_error["probabilities"] == [[0.95, 0.05], [0.05, 0.95]]


def test_cobyla_budget_meets_parameter_count_minimum():
    assert cobyla_maxiter(requested_maxiter=1, parameter_count=2) == 4
    assert cobyla_maxiter(requested_maxiter=1, parameter_count=4) == 6
    assert cobyla_maxiter(requested_maxiter=20, parameter_count=4) == 20


@pytest.mark.parametrize("algorithm", [run_qaoa, run_vqe])
def test_quantum_algorithms_reject_oversized_local_simulations(algorithm):
    data = WaterInput.model_validate(
        {
            "availableWater": 40,
            "zones": [
                {
                    "zone": f"Zone {index}",
                    "crop": "Rice",
                    "demand": 20,
                    "priority": 3,
                }
                for index in range(8)
            ],
        }
    )

    with pytest.raises(ValueError, match=f"{MAX_LOCAL_SIMULATION_QUBITS} QUBO qubits"):
        algorithm(data, allocation_unit=1)


@pytest.mark.parametrize("algorithm", [run_qaoa, run_vqe])
def test_noisy_mode_rejects_inputs_above_practical_qubit_limit(algorithm):
    data = WaterInput.model_validate(
        {
            "availableWater": 100,
            "zones": [
                {"zone": "A", "crop": "Rice", "demand": 40, "priority": 5},
                {"zone": "B", "crop": "Maize", "demand": 30, "priority": 4},
                {"zone": "D", "crop": "Pepper", "demand": 30, "priority": 3},
                {"zone": "F", "crop": "Mango", "demand": 15, "priority": 2},
                {"zone": "H", "crop": "Coconut", "demand": 10, "priority": 1},
            ],
        }
    )
    qubit_count = water_qubo(data, allocation_unit=5)[1].get_num_vars()

    assert qubit_count > MAX_NOISY_SIMULATION_QUBITS
    with pytest.raises(ValueError, match=f"Noisy local simulation is limited to {MAX_NOISY_SIMULATION_QUBITS}"):
        algorithm(data, allocation_unit=5, quantum_mode="noisy")


def test_evaluation_reports_all_algorithms_and_statistics(small_data):
    summaries = run_evaluation(
        small_data,
        allocation_unit=1,
        number_of_runs=1,
        shots=128,
        maxiter=20,
        seed=7,
    )

    assert [summary.algorithm for summary in summaries] == [
        "QAOA",
        "VQE",
        "Greedy",
        "Simulated Annealing",
    ]
    for summary in summaries:
        assert len(summary.runs) == 1
        assert summary.success_rate.mean == 1
        assert summary.objective_value.minimum == summary.objective_value.maximum
        assert summary.objective_value.standard_deviation == 0


def test_comparison_includes_quantum_and_classical_algorithms(small_data):
    results = run_comparison(small_data, allocation_unit=1)

    assert set(results) == {"qaoa", "vqe", "greedy", "simulatedAnnealing"}
    assert results["qaoa"].algorithm == "QAOA"
    assert results["vqe"].algorithm == "VQE"
    assert results["greedy"].algorithm == "Greedy"
    assert results["simulatedAnnealing"].algorithm == "Simulated Annealing"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))