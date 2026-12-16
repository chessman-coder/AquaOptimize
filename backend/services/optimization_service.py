from time import perf_counter
from typing import Any, Callable

from models.water_model import WaterInput
from models.water_model import AlgorithmResult
from algorithms.common import spsa_maxiter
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
    shots: int = 1024,
    maxiter: int = 30,
    seed: int = 42,
    quantum_mode: str = "ideal",
    post_process: bool = False,
    error_mitigation: bool = False,
    algorithm: str | None = None,
) -> dict[str, AlgorithmResult]:
    # algorithm set: run only that one (lets the UI show each finish in turn).
    if algorithm is not None:
        return {
            algorithm: _RUNNERS[algorithm](
                data, allocation_unit, fairness_weight, qaoa_reps,
                shots, maxiter, seed, quantum_mode, post_process, error_mitigation,
            )
        }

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
            error_mitigation=error_mitigation,
        ),
        "vqe": _run_timed(
            "VQE",
            run_vqe,
            data=data,
            allocation_unit=allocation_unit,
            fairness_weight=fairness_weight,
            shots=shots,
            maxiter=spsa_maxiter(maxiter),
            seed=seed,
            quantum_mode=quantum_mode,
            post_process=post_process,
            error_mitigation=error_mitigation,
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


_RUNNERS: dict[str, Callable[..., AlgorithmResult]] = {
    "qaoa": lambda d, u, f, r, sh, mi, se, qm, pp, em: _run_timed(
        "QAOA", run_qaoa, data=d, allocation_unit=u, fairness_weight=f,
        shots=sh, maxiter=mi, seed=se, reps=r, quantum_mode=qm, post_process=pp,
        error_mitigation=em,
    ),
    "vqe": lambda d, u, f, r, sh, mi, se, qm, pp, em: _run_timed(
        "VQE", run_vqe, data=d, allocation_unit=u, fairness_weight=f,
        shots=sh, maxiter=spsa_maxiter(mi), seed=se, quantum_mode=qm, post_process=pp,
        error_mitigation=em,
    ),
    "greedy": lambda d, u, f, r, sh, mi, se, qm, pp, em: _run_timed(
        "Greedy", run_greedy, data=d, fairness_weight=f,
    ),
    "simulatedAnnealing": lambda d, u, f, r, sh, mi, se, qm, pp, em: _run_timed(
        "Simulated Annealing", run_simulated_annealing, data=d,
        allocation_unit=u, fairness_weight=f, seed=se,
    ),
}
