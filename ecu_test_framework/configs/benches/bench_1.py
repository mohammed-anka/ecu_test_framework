"""Example bench inventory. Replace addresses with approved lab values."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BenchConfig:
    name: str
    description: str
    simulated: bool = True


BENCH = BenchConfig(name="bench_1", description="Starter simulation bench")
