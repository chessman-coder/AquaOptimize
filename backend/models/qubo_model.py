from math import floor

from models.water_model import WaterInput

def water_qubo(data: WaterInput, allocation_unit: float = 5.0, fairness_weight: float = 1.0):
    """
    Build a constrained water allocation model and convert it to QUBO.

    Each integer variable represents the number of allocation units
    assigned to a zone.
    """

    if allocation_unit <= 0:
        raise ValueError("Allocation unit must be greater than zero.")

    if fairness_weight < 0:
        raise ValueError("Fairness weight cannot be negative.")

    try:
        from qiskit_optimization import QuadraticProgram
        from qiskit_optimization.converters import QuadraticProgramToQubo
    except (ImportError, ModuleNotFoundError) as error:
        raise RuntimeError(
            "QUBO optimization requires a compatible qiskit-optimization installation. "
            "Install the dependencies listed in backend/requirements.txt."
        ) from error

    problem = QuadraticProgram("Water_Distribution_Optimization")

    # Convert available water into allocation units.
    available_units = floor(
        data.available_water / allocation_unit
    )

    # Create one integer variable for each zone.
    zone_variables = []
    total_maximum_units = 0

    for index, zone in enumerate(data.zones):
        variable_name = f"x_{index}"

        maximum_water = zone.demand

        maximum_units = floor(
            maximum_water / allocation_unit
        )
        total_maximum_units += maximum_units

        problem.integer_var(
            name=variable_name,
            lowerbound=0,
            upperbound=maximum_units
        )

        zone_variables.append(variable_name)

    # Allocate exactly the usable water. An "==" constraint needs no slack
    # qubits, unlike "<=" which adds ~log2(available_units) extra qubits
    # only to count unused water. The target is capped at total demand so
    # the constraint stays feasible when there is more water than demand.
    target_units = min(available_units, total_maximum_units)

    problem.linear_constraint(
        linear={
            variable_name: 1
            for variable_name in zone_variables
        },
        sense="==",
        rhs=target_units,
        name="water_availability"
    )

    # Objective:
    # Minimize:
    # - priority-weighted fulfillment
    # + fairness penalty.

    linear = {}
    quadratic = {}

    for index, zone in enumerate(data.zones):
        variable = zone_variables[index]

        # Negative coefficient because QUBO minimizes the objective.
        linear[variable] = (
            -zone.priority
            * allocation_unit
            / zone.demand
        )

    # Penalize differences in fulfillment rates.
    for i in range(len(data.zones)):
        zone_i = data.zones[i]
        variable_i = zone_variables[i]

        for j in range(i + 1, len(data.zones)):
            zone_j = data.zones[j]
            variable_j = zone_variables[j]

            coefficient_i = allocation_unit / zone_i.demand
            coefficient_j = allocation_unit / zone_j.demand

            # lambda * (rate_i - rate_j)^2
            quadratic[(variable_i, variable_i)] = (
                quadratic.get((variable_i, variable_i), 0)
                + fairness_weight * coefficient_i ** 2
            )

            quadratic[(variable_j, variable_j)] = (
                quadratic.get((variable_j, variable_j), 0)
                + fairness_weight * coefficient_j ** 2
            )

            quadratic[(variable_i, variable_j)] = (
                quadratic.get((variable_i, variable_j), 0)
                - 2 * fairness_weight
                * coefficient_i * coefficient_j
            )

    problem.minimize(
        linear=linear,
        quadratic=quadratic
    )

    # Convert integer variables and constraints into a binary QUBO.
    converter = QuadraticProgramToQubo()
    qubo = converter.convert(problem)
    return problem, qubo, converter

def scale_qubo_for_quantum(qubo):
    """Return a copy of the QUBO divided by its largest Ising coefficient.

    The water-rule penalty makes coefficients large (~1000), so a tiny change
    in a QAOA/VQE angle swings the circuit wildly and the optimizer cannot
    learn. Dividing every term by the same positive number keeps the same
    best answer (and the same ranking of all answers) while giving the
    optimizer a smooth landscape with coefficients of at most 1.
    """
    from copy import deepcopy

    operator, _ = qubo.to_ising()
    largest = max((abs(complex(c)) for c in operator.coeffs), default=0.0)
    if largest == 0:
        return qubo

    scaled = deepcopy(qubo)
    scaled.minimize(
        constant=qubo.objective.constant / largest,
        linear={
            name: value / largest
            for name, value in qubo.objective.linear.to_dict(use_name=True).items()
        },
        quadratic={
            names: value / largest
            for names, value in qubo.objective.quadratic.to_dict(use_name=True).items()
        },
    )
    return scaled
