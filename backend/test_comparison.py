
from models.water_model import WaterInput
from services.optimization_service import run_comparison


sample_data = WaterInput.model_validate({
    "availableWater": 100,
    "zones": [
        {
            "zone": "Zone A",
            "crop": "Rice",
            "demand": 50,
            "priority": 5,
        },
        {
            "zone": "Zone B",
            "crop": "Corn",
            "demand": 40,
            "priority": 4,
        },
        {
            "zone": "Zone C",
            "crop": "Vegetables",
            "demand": 30,
            "priority": 3,
        },
        {
            "zone": "Zone D",
            "crop": "Fruits",
            "demand": 20,
            "priority": 2,
        },
    ],
})


if __name__ == "__main__":
    results = run_comparison(
        data=sample_data,
        allocation_unit=5.0,
        fairness_weight=0.5,
        qaoa_reps=1,
        shots=1024,
        maxiter=100,
    )

    for result in results.values():
        print(f"\n========== {result.algorithm.upper()} RESULT ==========")
        print(result.model_dump(by_alias=True))
