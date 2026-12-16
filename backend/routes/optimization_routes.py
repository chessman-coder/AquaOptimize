import traceback

from fastapi import APIRouter, HTTPException
from typing import Literal

from pydantic import BaseModel, Field

from models.water_model import WaterInput, WaterZone
from models.allocation_unit import auto_allocation_unit
from models.qubo_model import water_qubo
from services.optimization_service import run_comparison

router = APIRouter(
    prefix="/api/optimization",
    tags=["Optimization"]
)

class OptimizationRequest(BaseModel):
    available_water: float = Field(alias="availableWater", gt=0)
    zones: list[WaterZone] = Field(min_length=1)
    # None (default): computed so each farm uses at most 4 qubits.
    allocation_unit: float | None = Field(default=None, alias="allocationUnit", gt=0)
    fairness_weight: float = Field(default=1.0, alias="fairnessWeight", ge=0)
    qaoa_reps: int = Field(default=1, alias="qaoaReps", ge=1)
    shots: int = Field(default=1024, ge=1)
    maxiter: int = Field(default=30, ge=10, le=100)
    seed: int = Field(default=42, ge=0)
    quantum_mode: Literal["ideal", "noisy", "fake_device"] = Field(default="ideal", alias="quantumMode")
    # Off: QAOA/VQE report only what the quantum circuit found (no fill step).
    post_process: bool = Field(default=False, alias="postProcess")
    # QAOA/VQE in noisy modes: also report mitigated circuit metrics.
    error_mitigation: bool = Field(default=False, alias="errorMitigation")
    # Optional: run just one algorithm instead of all four.
    algorithm: Literal["qaoa", "vqe", "greedy", "simulatedAnnealing"] | None = None


@router.post("/run")
def optimize_water(request: OptimizationRequest):
    try:
        data = WaterInput(
            availableWater=request.available_water,
            zones=request.zones,
        )
        unit = request.allocation_unit or auto_allocation_unit(data)

        results = run_comparison(
            data=data,
            allocation_unit=unit,
            fairness_weight=request.fairness_weight,
            qaoa_reps=request.qaoa_reps,
            shots=request.shots,
            maxiter=request.maxiter,
            seed=request.seed,
            quantum_mode=request.quantum_mode,
            post_process=request.post_process,
            error_mitigation=request.error_mitigation,
            algorithm=request.algorithm,
        )

        return {
            "success": True,
            "message": "Optimization completed successfully",
            "allocationUnit": unit,
            "results": {
                key: value.model_dump(by_alias=True)
                for key, value in results.items()
            }
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Optimization failed: {str(error)}"
        )


@router.post("/estimate")
def estimate_qubits(request: OptimizationRequest):
    try:
        data = WaterInput(
            availableWater=request.available_water,
            zones=request.zones,
        )
        unit = request.allocation_unit or auto_allocation_unit(data)
        _, qubo, _ = water_qubo(
            data=data,
            allocation_unit=unit,
            fairness_weight=request.fairness_weight,
        )
        qubit_count = qubo.get_num_vars()

        return {
            "qubitCount": qubit_count,
            "allocationUnit": unit,
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


