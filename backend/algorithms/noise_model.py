from __future__ import annotations

from math import isfinite
from typing import TYPE_CHECKING

from algorithms.common import QuantumDependencyError

if TYPE_CHECKING:
    from qiskit_aer.noise import NoiseModel

NOISE_PROBABILITY = 0.02

SINGLE_QUBIT_GATES = (
    "h", "id", "rx", "ry", "rz", "s", "sdg",
    "sx", "t", "tdg", "x", "y", "z",
)

TWO_QUBIT_GATES = ("cx", "cz", "swap")


def create_noise_model(
    probability: float = NOISE_PROBABILITY,
) -> "NoiseModel":
    """Create a bit-flip gate and readout noise model."""

    if not isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError(
            "Noise probability must be between 0 and 1."
        )

    try:
        from qiskit_aer.noise import (
            NoiseModel,
            ReadoutError,
            pauli_error,
        )
    except ImportError as error:
        raise QuantumDependencyError(
            "This noise model requires qiskit-aer."
        ) from error

    noise_model = NoiseModel()

    # Single-qubit X bit-flip error
    single_qubit_error = pauli_error([
        ("X", probability),
        ("I", 1 - probability),
    ])

    noise_model.add_all_qubit_quantum_error(
        single_qubit_error,
        list(SINGLE_QUBIT_GATES),
    )

    # Two-qubit bit-flip error on either qubit
    two_qubit_error = pauli_error([
        ("XI", probability / 2),
        ("IX", probability / 2),
        ("II", 1 - probability),
    ])

    noise_model.add_all_qubit_quantum_error(
        two_qubit_error,
        list(TWO_QUBIT_GATES),
    )

    # Bit-flip during measurement
    readout_error = ReadoutError([
        [1 - probability, probability],
        [probability, 1 - probability],
    ])

    noise_model.add_all_qubit_readout_error(readout_error)

    return noise_model