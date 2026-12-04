from models.water_model import WaterInput
from algorithms.qaoa import run_qaoa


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
    result = run_qaoa(
        data=sample_data,
        allocation_unit=5.0,
        fairness_weight=0.5,
        shots=1024,
        maxiter=100,
        reps=1,
    )

    print("\n========== QAOA RESULT ==========")
    print(result.model_dump(by_alias=True))
