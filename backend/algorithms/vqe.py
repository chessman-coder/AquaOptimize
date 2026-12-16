
from math import pi
from time import perf_counter

from algorithms.common import (
    QuantumDependencyError,
    MAX_AER_THREADS,
    fill_remaining_water,
    seed_quantum_randomness,
    is_feasible,
    make_algorithm_result,
    objective_value,
)
from algorithms.error_mitigation import run_mitigation
from algorithms.fake_device import (
    create_fake_device_backend,
    create_fake_device_pass_manager,
)
from algorithms.noise_model import create_noise_model
from models.qubo_model import scale_qubo_for_quantum, water_qubo
from models.water_model import WaterInput


def run_vqe(
    data: WaterInput,
    allocation_unit: float = 5.0,
    fairness_weight: float = 1.0,
    shots: int = 1024,
    maxiter: int = 15,
    seed: int = 42,
    quantum_mode: str = "ideal",
    cvar_alpha: float = 0.25,
    post_process: bool = False,
    error_mitigation: bool = False,
):
    """Optimize the irrigation QUBO using CVaR-VQE with SPSA."""

    if allocation_unit <= 0 or fairness_weight < 0:
        raise ValueError(
            "Allocation unit must be positive and fairness weight non-negative."
        )

    if shots < 1 or maxiter < 1 or seed < 0:
        raise ValueError(
            "Shots and maxiter must be positive and seed non-negative."
        )

    if not 0 < cvar_alpha <= 1:
        raise ValueError("CVaR alpha must be in (0, 1].")

    if quantum_mode not in {"ideal", "noisy", "fake_device"}:
        raise ValueError("Quantum mode must be 'ideal', 'noisy' or 'fake_device'.")

    start = perf_counter()
    seed_quantum_randomness(seed)

    # Build QUBO
    _, qubo, converter = water_qubo(
        data,
        allocation_unit,
        fairness_weight,
    )

    # Same best answer, but coefficients <= 1 so the angles are learnable.
    scaled_qubo = scale_qubo_for_quantum(qubo)
    qubit_count = qubo.get_num_vars()

    try:
        from qiskit import QuantumCircuit
        from qiskit.circuit import ParameterVector
        from qiskit.primitives import BackendSamplerV2
        from qiskit.transpiler import generate_preset_pass_manager
        from qiskit_aer import AerSimulator
        from qiskit_aer.primitives import SamplerV2
        from qiskit_algorithms.optimizers import SPSA
        from qiskit_optimization.minimum_eigensolvers import SamplingVQE

    except (ImportError, ModuleNotFoundError) as error:
        raise QuantumDependencyError(
            "VQE requires compatible Qiskit, Qiskit Aer, and "
            "Qiskit Optimization packages."
        ) from error

    try:
        backend_options = {
            "seed_simulator": seed,
            "max_parallel_threads": MAX_AER_THREADS,
        }

        if quantum_mode == "noisy":
            backend_options["method"] = "statevector"
            backend_options["noise_model"] = create_noise_model()

        # Hardware-efficient ansatz: every qubit gets its own RY angle in
        # every layer, so VQE can give each farm a different amount.
        # (Previously all qubits shared one angle per layer: 2 angles total.)
        layer_count = 2

        parameters = ParameterVector("theta", layer_count * qubit_count)
        ansatz = QuantumCircuit(qubit_count)

        for layer in range(layer_count):

            # Single-qubit rotations, one angle per qubit
            for qubit in range(qubit_count):
                ansatz.ry(parameters[layer * qubit_count + qubit], qubit)

            # Two-qubit entanglement
            if qubit_count > 1:
                for qubit in range(qubit_count - 1):
                    ansatz.cz(qubit, qubit + 1)

                if layer % 2:
                    ansatz.cz(qubit_count - 1, 0)

        # Equal-chance start (like QAOA): RY(pi/2) puts every qubit in |+>
        # and later layers start at 0 (CZ only changes phases), so every
        # allocation is equally likely at first. The old start used small
        # angles (< 1 rad), so most bits were 0 and untrained VQE left
        # ~40% of the water unused.
        initial_point = [
            pi / 2 if index < qubit_count else 0.0
            for index in range(ansatz.num_parameters)
        ]

        # Sampler used both while training and for the final measurement.
        if quantum_mode == "fake_device":
            # Compile to the real chip's gates and qubit connections, then
            # simulate with its measured noise.
            backend = create_fake_device_backend(seed)
            pass_manager = create_fake_device_pass_manager(
                backend, ansatz, seed
            )
            sampler = BackendSamplerV2(
                backend=backend,
                options={"default_shots": shots, "seed_simulator": seed},
            )
        else:
            sampler = SamplerV2(
                default_shots=shots,
                seed=seed,
                options={"backend_options": backend_options},
            )
            backend = AerSimulator(**backend_options)
            pass_manager = generate_preset_pass_manager(
                backend=backend, optimization_level=1
            )

        # SPSA costs 2 circuit runs per iteration, however many angles.
        optimizer = SPSA(
            maxiter=maxiter,
            learning_rate=0.05,
            perturbation=0.1,
            resamplings=1,
        )

        solver = SamplingVQE(
            sampler=sampler,
            ansatz=ansatz,
            optimizer=optimizer,
            initial_point=initial_point,
            # CVaR: optimize the best alpha-fraction of shots, not the
            # average, since only the best allocation matters.
            aggregation=cvar_alpha,
            pass_manager=pass_manager,
        )

    except (ImportError, TypeError, AttributeError) as error:
        raise QuantumDependencyError(
            "The installed Qiskit version does not expose the "
            "SamplingVQE/Sampler API required by this project."
        ) from error

    # Convert the scaled QUBO into an Ising Hamiltonian
    operator, _ = scaled_qubo.to_ising()

    # Run VQE optimization
    result = solver.compute_minimum_eigenvalue(operator)

    if result.optimal_parameters is None:
        raise RuntimeError(
            "VQE did not return optimized parameters."
        )

    # Prepare optimized circuit for measurement
    measured_circuit = ansatz.assign_parameters(
        result.optimal_parameters
    )
    measured_circuit.measure_all()
    measured_circuit = pass_manager.run(measured_circuit)

    counts = (
        sampler.run([measured_circuit])
        .result()[0]
        .data.meas.get_counts()
    )

    # Decode and select the best feasible allocation
    best_allocations = None
    best_objective = float("inf")

    for bitstring in counts:
        binary_solution = [
            int(bit)
            for bit in reversed(bitstring)
        ]

        decoded = converter.interpret(binary_solution)

        units = [round(float(value)) for value in decoded]

        if not is_feasible(data, [u * allocation_unit for u in units]):
            continue

        if post_process:
            # Classical post-processing: use leftover water where it helps.
            units = fill_remaining_water(
                data, units, allocation_unit, fairness_weight
            )
        allocations = [u * allocation_unit for u in units]

        value = objective_value(
            data,
            allocations,
            fairness_weight,
        )

        if value < best_objective:
            best_allocations = allocations
            best_objective = value

    if best_allocations is None:
        raise RuntimeError(
            "VQE completed, but none of its sampled QUBO states "
            "satisfied the original water constraints. "
            "Increase shots or adjust the allocation unit."
        )

    # Stop the clock first so mitigation does not distort algorithm timings.
    execution_time = perf_counter() - start

    mitigation = None
    if error_mitigation and quantum_mode != "ideal":
        mitigation = run_mitigation(
            backend=backend,
            pass_manager=pass_manager,
            circuit=result.optimal_circuit.assign_parameters(
                result.optimal_parameters
            ),
            operator=operator,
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
        "VQE",
        execution_time,
        fairness_weight,
        mitigation,
    )
