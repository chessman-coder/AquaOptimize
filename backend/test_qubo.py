from models.water_model import WaterInput
from models.qubo_model import water_qubo


sample_data = WaterInput.model_validate({
    "availableWater": 100,
    "zones": [
        {
            "zone": "Zone A",
            "crop": "Rice",
            "demand": 50,
            "priority": 5
        },
        {
            "zone": "Zone B",
            "crop": "Corn",
            "demand": 40,
            "priority": 4
        },
        {
            "zone": "Zone C",
            "crop": "Vegetables",
            "demand": 30,
            "priority": 3
        },
        {
            "zone": "Zone D",
            "crop": "Fruits",
            "demand": 20,
            "priority": 2
        }
    ]
})


original_problem, qubo_problem, converter = water_qubo(sample_data)

print("\n========== ORIGINAL MODEL ==========")
print(original_problem.prettyprint())

print("\n========== CONVERTED QUBO MODEL ==========")
print(qubo_problem.prettyprint())

print("\nNumber of binary variables:", qubo_problem.get_num_vars())
