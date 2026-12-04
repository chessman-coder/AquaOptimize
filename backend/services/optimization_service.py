from time import perf_counter
from typing import Any, Callable

from models.water_model import WaterInput
from models.water_model import AlgorithmResult
from algorithms.greedy import run_greedy
from algorithms.qaoa import run_qaoa
from algorithms.simulated_annealing import run_simulated_annealing
from algorithms.vqe import run_vqe


def _run_timed(
    algorithm_name: str,
    algorithm: Callable[..., AlgorithmResult],
    **kwargs: Any,
) -> AlgorithmResult:
    print(f"[timing] Starting {algorithm_name}", flush=True)
    start_time = perf_counter()
    try:
        result = algorithm(**kwargs)
    except Exception:
        print(
            f"[timing] {algorithm_name} failed after "
            f"{perf_counter() - start_time:.3f} seconds",
            flush=True,
        )
        raise

    print(
        f"[timing] {algorithm_name} completed in "
        f"{perf_counter() - start_time:.3f} seconds",
        flush=True,
    )
    return result


def run_comparison(
    data: WaterInput,
    allocation_unit: float = 5.0,
    fairness_weight: float = 1.0,
    qaoa_reps: int = 1,
    shots: int = 32,
    maxiter: int = 1,
    seed: int = 42,
    quantum_mode: str = "ideal",
    post_process: bool = True,
) -> dict[str, AlgorithmResult]:
    results: dict[str, AlgorithmResult] = {
        "qaoa": _run_timed(
            "QAOA",
            run_qaoa,
            data=data,
            allocation_unit=allocation_unit,
            fairness_weight=fairness_weight,
            shots=shots,
            maxiter=maxiter,
            seed=seed,
            reps=qaoa_reps,
            quantum_mode=quantum_mode,
            post_process=post_process,
        ),
        "vqe": _run_timed(
            "VQE",
            run_vqe,
            data=data,
            allocation_unit=allocation_unit,
            fairness_weight=fairness_weight,
            shots=shots,
            maxiter=maxiter,
            seed=seed,
            quantum_mode=quantum_mode,
            post_process=post_process,
        ),
    }

    greedy_result = _run_timed(
        "Greedy",
        run_greedy,
        data=data,
        fairness_weight=fairness_weight,
    )
    annealing_result = _run_timed(
        "Simulated Annealing",
        run_simulated_annealing,
        data=data,
        allocation_unit=allocation_unit,
        fairness_weight=fairness_weight,
        seed=seed,
    )

    results["greedy"] = greedy_result
    results["simulatedAnnealing"] = annealing_result
    return results
