"""Warehouse layout: halls of pallet racks as validated, immutable configuration."""

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt


class LayoutModel(BaseModel):
    """Base for the layout models: immutable, and unknown fields are rejected."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)


class Passage(LayoutModel):
    """A passage under a rack row: level 0 is missing at width positions, from start on."""

    start: NonNegativeInt
    width: PositiveInt = 3


class RackRow(LayoutModel):
    """One rack row along an aisle: positions side by side, levels counted from 0 at the floor."""

    positions: PositiveInt
    levels: PositiveInt
    passages: tuple[Passage, ...] = ()

    @property
    def capacity(self) -> int:
        """Pallet positions in the row: positions x levels, minus level 0 under each passage."""
        return self.positions * self.levels - sum(passage.width for passage in self.passages)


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
