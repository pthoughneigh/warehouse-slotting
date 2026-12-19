"""Warehouse layout: halls of pallet racks as validated, immutable configuration."""

from itertools import pairwise
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator


class LayoutModel(BaseModel):
    """Base for the layout models: immutable, and unknown fields are rejected."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)


class FloorSection(LayoutModel):
    """A run of positions on level 1: from start on, width positions wide."""

    start: PositiveInt
    width: PositiveInt = 3


class Passage(FloorSection):
    """A passage under a rack row: level 1 is missing at width positions, from start on."""


class RackRow(LayoutModel):
    """One rack row along an aisle: positions and levels numbered from 1, level 1 at the floor."""

    positions: PositiveInt
    levels: PositiveInt
    passages: tuple[Passage, ...] = ()

    @property
    def capacity(self) -> int:
        """Pallet positions in the row: positions x levels, minus level 1 under each passage."""
        return self.positions * self.levels - sum(passage.width for passage in self.passages)

    @model_validator(mode="after")
    def check_passages_fit_in_row(self) -> Self:
        """Reject a passage that runs past the last position of the row."""

        for passage in self.passages:
            if passage.start + passage.width - 1 > self.positions:
                raise ValueError(
                    f"passage from position {passage.start} with width {passage.width} "
                    f"does not fit in {self.positions} positions"
                )

        return self

    @model_validator(mode="after")
    def check_passages_do_not_overlap(self) -> Self:
        """Reject passages that share a position."""
        passages_sorted = sorted(self.passages, key=lambda passage: passage.start)
        for first, second in pairwise(passages_sorted):
            if first.start + first.width - 1 >= second.start:
                raise ValueError(f"passages from position {first.start} and {second.start} overlap")

        return self


class Aisle(LayoutModel):
    """One aisle: one or two rack rows facing it."""

    rack_rows: tuple[RackRow, ...] = Field(min_length=1, max_length=2)

    @property
    def capacity(self) -> int:
        """Pallet positions in the aisle: the sum over its rack rows."""
        return sum(row.capacity for row in self.rack_rows)


class Hall(LayoutModel):
    """One hall: its aisles in order, each with its own rack rows."""

    name: str = Field(min_length=1)
    aisles: tuple[Aisle, ...] = Field(min_length=1)
    dangerous_goods: bool = False

    @property
    def capacity(self) -> int:
        """Pallet positions in the hall: the sum over its aisles."""
        return sum(aisle.capacity for aisle in self.aisles)
