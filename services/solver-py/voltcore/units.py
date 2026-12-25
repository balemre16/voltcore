"""Centralized SI unit conversion and Per-Unit (pu) utility layer for VoltCore."""
from __future__ import annotations

import math
from dataclasses import dataclass
import pint

ureg = pint.UnitRegistry()
Q_ = ureg.Quantity


def to_si(value: float, unit: str, target_unit: str) -> float:
    """Convert value from `unit` to `target_unit` using pint."""
    q = Q_(value, unit)
    return float(q.to(target_unit).magnitude)


@dataclass(frozen=True)
class PerUnitBase:
    """Three-phase per-unit base quantities."""
    s_base_va: float
    v_base_ll_v: float
    freq_hz: float = 50.0

    @property
    def z_base_ohm(self) -> float:
        return (self.v_base_ll_v ** 2) / self.s_base_va

    @property
    def i_base_a(self) -> float:
        return self.s_base_va / (math.sqrt(3.0) * self.v_base_ll_v)

    @property
    def y_base_s(self) -> float:
        return 1.0 / self.z_base_ohm

    def to_pu_voltage(self, v_ll_v: float) -> float:
        return v_ll_v / self.v_base_ll_v

    def from_pu_voltage(self, v_pu: float) -> float:
        return v_pu * self.v_base_ll_v

    def to_pu_impedance(self, z_ohm: complex) -> complex:
        return z_ohm / self.z_base_ohm

    def from_pu_impedance(self, z_pu: complex) -> complex:
        return z_pu * self.z_base_ohm

    def to_pu_power(self, s_va: complex) -> complex:
        return s_va / self.s_base_va

    def from_pu_power(self, s_pu: complex) -> complex:
        return s_pu * self.s_base_va

    def to_pu_current(self, i_a: complex) -> complex:
        return i_a / self.i_base_a

    def from_pu_current(self, i_pu: complex) -> complex:
        return i_pu * self.i_base_a
