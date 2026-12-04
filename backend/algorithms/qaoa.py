from time import perf_counter

from algorithms.common import (
    QuantumDependencyError,
    MAX_AER_THREADS,
    ensure_local_simulation_is_safe,
    is_feasible,
    make_algorithm_result,
    objective_value,
    cobyla_maxiter,
)
from algorithms.noise_model import create_noise_model
from models.qubo_model import water_qubo
from models.water_model import WaterInput
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2
from qiskit_optimization.optimizers import COBYLA
from qiskit_optimization.algorithms import MinimumEigenOptimizer
from qiskit_optimization.minimum_eigensolvers import QAOA


def run_qaoa(
    data: WaterInput,
    reps: int = 1,
    allocation_unit: float = 5.0,
    fairness_weight: float = 2.0,
    shots: int = 32,
    maxiter: int = 1,
    seed: int = 42,
    quantum_mode: str = "ideal",
):

    if reps < 1:
        raise ValueError("QAOA reps must be at least 1.")

    if shots < 1:
        raise ValueError("Shots must be at least 1.")

    if maxiter < 1:
        raise ValueError("Maximum iterations must be at least 1.")

    if seed < 0:
        raise ValueError("Seed cannot be negative.")
    if quantum_mode not in {"ideal", "noisy"}:
        raise ValueError("Quantum mode must be 'ideal' or 'noisy'.")

    start_time = perf_counter()

    # QAOA and VQE both optimize this exact converted QUBO/Ising objective.
    _, qubo, converter = water_qubo(
        data=data,
        allocation_unit=allocation_unit,
        fairness_weight=fairness_weight,
    )
    ensure_local_simulation_is_safe(
        qubo.get_num_vars(), noisy=quantum_mode == "noisy"
    )

    try:
        backend_options = {
            "seed_simulator": seed,
            "max_parallel_threads": MAX_AER_THREADS,
        }
        if quantum_mode == "noisy":
            # MPS avoids the exponential memory cost of density-matrix
            # simulation for noisy circuits.
            backend_options["method"] = "matrix_product_state"
            backend_options["noise_model"] = create_noise_model()
        backend = AerSimulator(**backend_options)
        pass_manager = generate_preset_pass_manager(backend=backend, optimization_level=1)
        sampler = SamplerV2(
            default_shots=shots,
            seed=seed,
            options={"backend_options": backend_options},
        )
        qaoa = QAOA(
            sampler=sampler,
            optimizer=COBYLA(maxiter=cobyla_maxiter(maxiter, 2 * reps)),
            reps=reps,
            pass_manager=pass_manager,
        )
        result = MinimumEigenOptimizer(qaoa).solve(qubo)
    except (ImportError, TypeError, AttributeError) as error:
        raise QuantumDependencyError(
            "The installed Qiskit versions have incompatible QAOA/Sampler APIs. "
            "Install compatible versions from backend/requirements.txt."
        ) from error

    samples = result.samples or ([] if result.x is None else [result])
    best_allocations = None
    best_objective = float("inf")
    for sample in samples:
        binary_solution = getattr(sample, "x", None)
        if binary_solution is None:
            continue
        decoded = converter.interpret(binary_solution)
        allocations = [round(float(value)) * allocation_unit for value in decoded]
        if not is_feasible(data, allocations):
            continue
        value = objective_value(data, allocations, fairness_weight)
        if value < best_objective:
            best_allocations, best_objective = allocations, value

    if best_allocations is None:
        raise RuntimeError(
            "QAOA completed, but none of its sampled QUBO states satisfied the original water constraints. "
            "Increase shots or adjust the allocation unit."
        )

    return make_algorithm_result(
        data,
        best_allocations,
        "QAOA",
        perf_counter() - start_time,
        fairness_weight,
    )
