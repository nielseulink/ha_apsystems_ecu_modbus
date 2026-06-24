"""Daily energy baseline calculations without Home Assistant dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass
class DailyEnergyTracker:
    """Track today energy from lifetime total using a midnight baseline."""

    baseline_date: date | None = None
    baseline_kwh: float | None = None

    def compute(self, total_energy_kwh: float | None, today: date | None = None) -> float | None:
        if total_energy_kwh is None:
            return None

        current_day = today or date.today()
        if self.baseline_date != current_day or self.baseline_kwh is None:
            self.baseline_date = current_day
            self.baseline_kwh = total_energy_kwh
            return 0.0

        if total_energy_kwh < self.baseline_kwh:
            self.baseline_kwh = total_energy_kwh

        return max(0.0, total_energy_kwh - self.baseline_kwh)

    def restore(self, baseline_date: date, baseline_kwh: float) -> None:
        self.baseline_date = baseline_date
        self.baseline_kwh = baseline_kwh
