from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from models.water_model import WaterInput, WaterZone
from services.evaluation_service import run_evaluation


router = APIRouter(prefix="/api/evaluation", tags=["Evaluation"])


class EvaluationRequest(BaseModel):
    available_water: float = Field(alias="availableWater", gt=0)
    zones: list[WaterZone] = Field(min_length=1)
    allocation_unit: float = Field(default=5.0, alias="allocationUnit", gt=0)
    fairness_weight: float = Field(default=1.0, alias="fairnessWeight", ge=0)
    qaoa_reps: int = Field(default=1, alias="qaoaReps", ge=1)
    shots: int = Field(default=512, ge=1)
    maxiter: int = Field(default=30, ge=1)
    seed: int = Field(default=42, ge=0)
    number_of_runs: int = Field(default=5, alias="numberOfRuns", ge=1, le=100)


@router.post("/run")
def evaluate_algorithms(request: EvaluationRequest):
    try:
        data = WaterInput(
            availableWater=request.available_water,
            zones=request.zones,
        )
        summaries = run_evaluation(
            data=data,
            allocation_unit=request.allocation_unit,
            fairness_weight=request.fairness_weight,
            number_of_runs=request.number_of_runs,
            qaoa_reps=request.qaoa_reps,
            shots=request.shots,
            maxiter=request.maxiter,
            seed=request.seed,
        )
        return {
            "success": True,
            "results": [item.model_dump(by_alias=True) for item in summaries],
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {error}") from error