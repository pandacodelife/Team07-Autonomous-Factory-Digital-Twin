"""Validated inputs for the Assignment 2 two-station reference line."""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    horizon_min: int = 480
    arrival_interval_min: int = 6
    m1_min: int = 4
    m2_min: int = 6
    fault_start_min: int | None = None
    fault_end_min: int | None = None
    seed: int = 42
    arrival_jitter_min: int = 0
    dedicated_workers: bool = False

    def __post_init__(self):
        if not isinstance(self.scenario_id, str) or not self.scenario_id.strip():
            raise ValueError("scenario ID is required")
        for name in ("horizon_min", "arrival_interval_min", "m1_min", "m2_min"):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if self.horizon_min > 10080:
            raise ValueError("shift cannot exceed seven days (10080 minutes)")
        if type(self.arrival_jitter_min) is not int or not 0 <= self.arrival_jitter_min < self.arrival_interval_min:
            raise ValueError("arrival jitter must be nonnegative and less than arrival interval")
        if type(self.dedicated_workers) is not bool:
            raise ValueError("dedicated_workers must be a boolean")
        if type(self.seed) is not int:
            raise ValueError("seed must be an integer")
        start, end = self.fault_start_min, self.fault_end_min
        if (start is None) != (end is None):
            raise ValueError("fault requires both start and end")
        if start is not None and (type(start) is not int or type(end) is not int
                                  or not 0 <= start < end <= self.horizon_min):
            raise ValueError("fault interval must be within the shift")

    def to_dict(self):
        return {**asdict(self), "factory_id": "reference_line", "policy": "FIFO",
                "time_unit": "minute"}


SCENARIOS = {
    "normal": Scenario("normal"),
    "high_demand": Scenario("high_demand", arrival_interval_min=4),
    "machine_fault": Scenario("machine_fault", fault_start_min=124, fault_end_min=184),
}
