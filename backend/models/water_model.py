from pydantic import BaseModel, ConfigDict, Field, model_validator

class WaterZone(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    zone: str
    crop: str
    demand: float = Field(gt=0)
    priority: int = Field(ge=0, le=5)

class WaterInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    available_water: float = Field(alias="availableWater", gt=0)
    zones: list[WaterZone] = Field(min_length=1)

    @model_validator(mode="after")

    def validate_zones(self):
        names = [zone.zone.strip().lower() for zone in self.zones]

        if any(not name for name in names):
            raise ValueError("Zone names cannot be empty.")

        if len(names) != len(set(names)):
            raise ValueError("Zone names must be unique.")

        if any(not zone.crop.strip() for zone in self.zones):
            raise ValueError("Crop names cannot be empty.")

        return self

class Allocation(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    zone: str
    allocated_water: float = Field(alias="allocatedWater")
    unmet_demand: float = Field(alias="unmetDemand")
    fulfillment_rate: float = Field(alias="fulfillmentRate")

class MitigatedMetric(BaseModel):
    raw: float
    mitigated: float
    # Noiseless simulation, for reference only.
    ideal: float

class MitigationResult(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    expected_cost: MitigatedMetric = Field(alias="expectedCost")
    feasible_probability: MitigatedMetric = Field(alias="feasibleProbability")
    mitigation_time: float = Field(alias="mitigationTime")

class AlgorithmResult(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    algorithm: str
    execution_time: float = Field(alias="executionTime")
    water_utilization: float = Field(alias="waterUtilization")
    unmet_demand: float = Field(alias="unmetDemand")
    fairness_score: float = Field(alias="fairnessScore")
    objective_value: float = Field(default=0.0, alias="objectiveValue")
    constraint_violations: int = Field(default=0, alias="constraintViolations")
    allocations: list[Allocation]
    # Only set for QAOA/VQE when error mitigation ran.
    mitigation: MitigationResult | None = None

class EvaluationRunResult(AlgorithmResult):
    objective_value: float = Field(alias="objectiveValue")
    constraint_violations: int = Field(alias="constraintViolations")
    success_rate: float = Field(alias="successRate")

class MetricSummary(BaseModel):
    mean: float
    minimum: float
    maximum: float
    standard_deviation: float = Field(alias="standardDeviation")

class EvaluationAlgorithmSummary(BaseModel):
    algorithm: str
    objective_value: MetricSummary = Field(alias="objectiveValue")
    unmet_demand: MetricSummary = Field(alias="unmetDemand")
    water_utilization: MetricSummary = Field(alias="waterUtilization")
    fairness_score: MetricSummary = Field(alias="fairnessScore")
    execution_time: MetricSummary = Field(alias="executionTime")
    constraint_violations: MetricSummary = Field(alias="constraintViolations")
    success_rate: MetricSummary = Field(alias="successRate")
    runs: list[EvaluationRunResult]
