"""Simulation of real IBM hardware using a Qiskit fake device.

A fake device is an offline snapshot of a real IBM quantum computer: its
measured gate/readout errors, decoherence times (T1/T2), qubit connectivity
and native gate set. Circuits are compiled to that hardware and simulated
with its noise, so results reflect what the real chip would return.
"""

from algorithms.common import MAX_AER_THREADS, QuantumDependencyError

FAKE_DEVICE_NAME = "FakeAachen"  # 156-qubit IBM Heron processor (lowest errors installed)
OPTIMIZATION_LEVEL = 3  # fewer SWAP/2-qubit gates than level 1 (~20% here)


def create_fake_device_backend(seed: int):
    """Return an Aer simulator that mimics the fake IBM device."""
    try:
        from qiskit_aer import AerSimulator
        from qiskit_ibm_runtime.fake_provider import FakeAachen
    except ImportError as error:
        raise QuantumDependencyError(
            "Fake device mode requires qiskit-ibm-runtime. "
            "Install the dependencies listed in backend/requirements.txt."
        ) from error

    return AerSimulator.from_backend(
        FakeAachen(),
        seed_simulator=seed,
        max_parallel_threads=MAX_AER_THREADS,
        # Noise is sampled per shot, which scales far better than a
        # density matrix for circuits of ~15 qubits.
        method="statevector",
        # shot_branching_enable is deliberately off: it was ~13% faster but
        # made results change between runs even with the same seed.
    )


def _active_qubits(circuit) -> set[int]:
    return {
        circuit.find_bit(qubit).index
        for instruction in circuit.data
        if instruction.operation.name != "barrier"
        for qubit in instruction.qubits
    }


def _best_region(backend, size: int) -> list[int]:
    """Pick a connected set of `size` physical qubits with low error rates.

    Grows a region from every starting qubit, always adding the neighbour
    with the lowest two-qubit-gate + readout error, and keeps the best one.
    """
    target = backend.target
    two_qubit_gates = [
        name for name in ("ecr", "cz", "cx") if name in target.operation_names
    ]

    def edge_error(a: int, b: int) -> float:
        for name in two_qubit_gates:
            props = target[name].get((a, b)) or target[name].get((b, a))
            if props is not None and props.error is not None:
                return props.error
        return 1.0

    def readout_error(qubit: int) -> float:
        props = target["measure"].get((qubit,))
        return props.error if props is not None and props.error is not None else 0.0

    coupling_map = backend.coupling_map
    neighbours = {qubit: set() for qubit in range(coupling_map.size())}
    for a, b in coupling_map.get_edges():
        neighbours[a].add(b)
        neighbours[b].add(a)

    best_score, best_region = float("inf"), None
    for start in neighbours:
        region, score = {start}, readout_error(start)
        while len(region) < size:
            candidates = [
                (edge_error(inside, outside) + readout_error(outside), outside)
                for inside in region
                for outside in neighbours[inside]
                if outside not in region
            ]
            if not candidates:
                break
            added_score, added = min(candidates)
            region.add(added)
            score += added_score
        if len(region) == size and score < best_score:
            best_score, best_region = score, sorted(region)

    if best_region is None:
        raise ValueError(
            f"{FAKE_DEVICE_NAME} has no connected region of {size} qubits."
        )
    return best_region


def create_fake_device_pass_manager(backend, circuit, seed: int):
    """Compile for the fake device without growing the simulation.

    On the full chip the compiler may route through extra physical qubits
    (e.g. 18 logical -> 24 simulated qubits for VQE), and every extra qubit
    doubles simulation cost. If that happens, compilation is restricted to
    a connected low-error region of exactly as many qubits as the circuit.
    """
    from qiskit.transpiler import CouplingMap, generate_preset_pass_manager

    full_chip = generate_preset_pass_manager(
        backend=backend,
        optimization_level=OPTIMIZATION_LEVEL,
        seed_transpiler=seed,
    )
    if len(_active_qubits(full_chip.run(circuit))) <= circuit.num_qubits:
        return full_chip

    region = set(_best_region(backend, circuit.num_qubits))
    region_map = CouplingMap([
        edge for edge in backend.coupling_map.get_edges()
        if edge[0] in region and edge[1] in region
    ])
    return generate_preset_pass_manager(
        backend=backend,
        coupling_map=region_map,
        optimization_level=OPTIMIZATION_LEVEL,
        seed_transpiler=seed,
    )
