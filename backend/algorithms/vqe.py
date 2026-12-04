
from time import perf_counter

from algorithms.common import (
    QuantumDependencyError,
    MAX_AER_THREADS,
    fill_remaining_water,
    is_feasible,
    make_algorithm_result,
    objective_value,
)
from algorithms.fake_device import (
    create_fake_device_backend,
    create_fake_device_pass_manager,
)
from algorithms.noise_model import create_noise_model
from models.qubo_model import water_qubo
from models.water_model import WaterInput


def run_vqe(
    data: WaterInput,
    allocation_unit: float = 5.0,
    fairness_weight: float = 1.0,
    shots: int = 32,
    maxiter: int = 2,
    seed: int = 42,
    quantum_mode: str = "ideal",
):
    """Optimize the irrigation QUBO using VQE with SPSA."""

    if allocation_unit <= 0 or fairness_weight < 0:
        raise ValueError(
            "Allocation unit must be positive and fairness weight non-negative."
        )

    if shots < 1 or maxiter < 1 or seed < 0:
        raise ValueError(
            "Shots and maxiter must be positive and seed non-negative."
        )

    if quantum_mode not in {"ideal", "noisy", "fake_device"}:
        raise ValueError("Quantum mode must be 'ideal', 'noisy' or 'fake_device'.")

    start = perf_counter()

    # Build QUBO
    _, qubo, converter = water_qubo(
        data,
        allocation_unit,
        fairness_weight,
    )

    qubit_count = qubo.get_num_vars()


    try:
        from qiskit import QuantumCircuit
        from qiskit.circuit import ParameterVector
        from qiskit.primitives import BackendEstimatorV2, BackendSamplerV2
        from qiskit_aer.primitives import EstimatorV2, SamplerV2
        from qiskit_algorithms.minimum_eigensolvers import VQE
        from qiskit_algorithms.optimizers import SPSA

    except (ImportError, ModuleNotFoundError) as error:
        raise QuantumDependencyError(
            "VQE requires compatible Qiskit, Qiskit Aer, and "
            "Qiskit Algorithms packages."
        ) from error

    try:
        backend_options = {
            "seed_simulator": seed,
            "max_parallel_threads": MAX_AER_THREADS,
        }

        if quantum_mode == "noisy":
            backend_options["method"] = "matrix_product_state"
            backend_options["noise_model"] = create_noise_model()

        # Lightweight variational ansatz
        layer_count = 2

        parameters = ParameterVector("theta", layer_count)
        ansatz = QuantumCircuit(qubit_count)

        for layer, parameter in enumerate(parameters):

            # Single-qubit rotations
            for qubit in range(qubit_count):
                ansatz.ry(parameter, qubit)

            # Two-qubit entanglement
            if qubit_count > 1:
                for qubit in range(qubit_count - 1):
                    ansatz.cz(qubit, qubit + 1)

                if layer % 2:
                    ansatz.cz(qubit_count - 1, 0)

        initial_point = [
            ((seed + index) % 17) / 17
            for index in range(ansatz.num_parameters)
        ]

        # Estimator for calculating Hamiltonian energy
        pass_manager = None
        if quantum_mode == "fake_device":
            # Compile to the real chip's gates and qubit connections, then
            # simulate with its measured noise.
            backend = create_fake_device_backend(seed)
            pass_manager = create_fake_device_pass_manager(
                backend, ansatz, seed
            )
            estimator = BackendEstimatorV2(
                backend=backend,
                options={
                    "default_precision": 1 / shots**0.5,
                    "seed_simulator": seed,
                },
            )
        else:
            estimator = EstimatorV2(
                options={
                    "default_precision": (
                        1 / shots**0.5
                        if quantum_mode == "noisy"
                        else 0.0
                    ),
                    "backend_options": backend_options,
                }
            )

        # SPSA optimizer
        optimizer = SPSA(
            maxiter=maxiter,
            learning_rate=0.05,
            perturbation=0.1,
            resamplings=1,
        )

        solver = VQE(
            estimator=estimator,
            ansatz=ansatz,
            optimizer=optimizer,
            initial_point=initial_point,
            transpiler=pass_manager,
        )

    except (ImportError, TypeError, AttributeError) as error:
        raise QuantumDependencyError(
            "The installed Qiskit version does not expose the "
            "VQE/Estimator API required by this project."
        ) from error

    # Convert QUBO into Ising Hamiltonian
    operator, _ = qubo.to_ising()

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

    # Sample optimized circuit
    if quantum_mode == "fake_device":
        measured_circuit = pass_manager.run(measured_circuit)
        sampler = BackendSamplerV2(
            backend=backend,
            options={"default_shots": shots, "seed_simulator": seed},
        )
    else:
        sampler = SamplerV2(
            default_shots=shots,
            seed=seed,
            options={
                "backend_options": backend_options,
            },
        )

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

    return make_algorithm_result(
        data,
        best_allocations,
        "VQE",
        perf_counter() - start,
        fairness_weight,
    )
