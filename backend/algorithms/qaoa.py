from time import perf_counter

from algorithms.common import (
    QuantumDependencyError,
    MAX_AER_THREADS,
    fill_remaining_water,
    seed_quantum_randomness,
    is_feasible,
    make_algorithm_result,
    objective_value,
    cobyla_maxiter,
)
from algorithms.error_mitigation import run_mitigation
from algorithms.fake_device import (
    create_fake_device_backend,
    create_fake_device_pass_manager,
)
from algorithms.noise_model import create_noise_model
from models.qubo_model import scale_qubo_for_quantum, water_qubo
from models.water_model import WaterInput
from qiskit.primitives import BackendSamplerV2
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2
from qiskit_optimization.optimizers import COBYLA
from qiskit_optimization.algorithms import MinimumEigenOptimizer
from qiskit_optimization.minimum_eigensolvers import QAOA


QUANTUM_MODES = {"ideal", "noisy", "fake_device"}


def run_qaoa(
    data: WaterInput,
    reps: int = 1,
    allocation_unit: float = 5.0,
    fairness_weight: float = 1.0,
    shots: int = 1024,
    maxiter: int = 30,
    seed: int = 42,
    quantum_mode: str = "ideal",
    cvar_alpha: float = 0.25,
    post_process: bool = False,
    error_mitigation: bool = False,
):

    if reps < 1:
        raise ValueError("QAOA reps must be at least 1.")

    if shots < 1:
        raise ValueError("Shots must be at least 1.")

    if maxiter < 1:
        raise ValueError("Maximum iterations must be at least 1.")

    if seed < 0:
        raise ValueError("Seed cannot be negative.")
    if not 0 < cvar_alpha <= 1:
        raise ValueError("CVaR alpha must be in (0, 1].")
    if quantum_mode not in QUANTUM_MODES:
        raise ValueError("Quantum mode must be 'ideal', 'noisy' or 'fake_device'.")

    start_time = perf_counter()
    seed_quantum_randomness(seed)

    # QAOA and VQE both optimize this exact converted QUBO/Ising objective.
    _, qubo, converter = water_qubo(
        data=data,
        allocation_unit=allocation_unit,
        fairness_weight=fairness_weight,
    )
    # Same best answer, but coefficients <= 1 so the angles are learnable.
    scaled_qubo = scale_qubo_for_quantum(qubo)

    try:
        backend_options = {
            "seed_simulator": seed,
            "max_parallel_threads": MAX_AER_THREADS,
        }
        if quantum_mode == "noisy":
            # Statevector with noise samples errors per shot (trajectories).
            # MPS was much slower here: the fairness term couples every pair
            # of farms, so the circuit is highly entangled.
            backend_options["method"] = "statevector"
            backend_options["noise_model"] = create_noise_model()
        if quantum_mode == "fake_device":
            # Compile to the real chip's gates and qubit connections, then
            # simulate with its measured noise.
            from qiskit.circuit.library import QAOAAnsatz

            backend = create_fake_device_backend(seed)
            operator, _ = scaled_qubo.to_ising()
            pass_manager = create_fake_device_pass_manager(
                backend, QAOAAnsatz(operator, reps=reps), seed
            )
            sampler = BackendSamplerV2(
                backend=backend,
                options={"default_shots": shots, "seed_simulator": seed},
            )
        else:
            backend = AerSimulator(**backend_options)
            sampler = SamplerV2(
                default_shots=shots,
                seed=seed,
                options={"backend_options": backend_options},
            )
            pass_manager = generate_preset_pass_manager(
                backend=backend, optimization_level=1
            )
        qaoa = QAOA(
            sampler=sampler,
            optimizer=COBYLA(maxiter=cobyla_maxiter(maxiter, 2 * reps)),
            reps=reps,
            pass_manager=pass_manager,
            # CVaR: optimize the best alpha-fraction of shots, not the
            # average, since only the best allocation matters.
            aggregation=cvar_alpha,
        )
        result = MinimumEigenOptimizer(qaoa).solve(scaled_qubo)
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
        units = [round(float(value)) for value in decoded]
        if not is_feasible(data, [u * allocation_unit for u in units]):
            continue
        if post_process:
            # Classical post-processing: use leftover water where it helps.
            units = fill_remaining_water(data, units, allocation_unit, fairness_weight)
        allocations = [u * allocation_unit for u in units]
        value = objective_value(data, allocations, fairness_weight)
        if value < best_objective:
            best_allocations, best_objective = allocations, value

    if best_allocations is None:
        raise RuntimeError(
            "QAOA completed, but none of its sampled QUBO states satisfied the original water constraints. "
            "Increase shots or adjust the allocation unit."
        )

    # Stop the clock first so mitigation does not distort algorithm timings.
    execution_time = perf_counter() - start_time

    mitigation = None
    if error_mitigation and quantum_mode != "ideal":
        solver_result = result.min_eigen_solver_result
        mitigation = run_mitigation(
            backend=backend,
            pass_manager=pass_manager,
            circuit=solver_result.optimal_circuit.assign_parameters(
                solver_result.optimal_parameters
            ),
            operator=scaled_qubo.to_ising()[0],
            is_feasible_bits=lambda bits: is_feasible(
                data,
                [
                    round(float(value)) * allocation_unit
                    for value in converter.interpret(bits)
                ],
            ),
            seed=seed,
        )

    return make_algorithm_result(
        data,
        best_allocations,
        "QAOA",
        execution_time,
        fairness_weight,
        mitigation,
    )
