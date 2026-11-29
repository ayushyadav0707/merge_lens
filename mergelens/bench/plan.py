"""Execution rules for the frozen post-gate analysis plan."""

from collections.abc import Mapping
from decimal import Decimal
from hashlib import sha256


FROZEN_PLAN_HASH = "7834ee1bf03067402f944e6825361e520dcb7875a694fc6d8a5307243b7be970"
BOOTSTRAP_SEED = 953


def verify_frozen_plan(contents: bytes) -> str:
    digest = sha256(contents).hexdigest()
    if digest != FROZEN_PLAN_HASH:
        raise ValueError("Frozen analysis plan hash does not match the supported scoring rules")
    return digest


def frozen_cutoffs(durations: Mapping[str, float]) -> tuple[int, Decimal]:
    """Use a ceiling 10% test prefix and 10% of fixed cumulative duration."""
    duration = sum((Decimal(str(seconds)) for seconds in durations.values()), Decimal(0))
    return (len(durations) + 9) // 10, duration / 10
