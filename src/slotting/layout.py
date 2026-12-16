"""Warehouse layout: halls of pallet racks as validated, immutable configuration."""

from pydantic import BaseModel, ConfigDict, PositiveInt
from pydantic import Field as Field


class LayoutModel(BaseModel):
    """Base for the layout models: immutable, and unknown fields are rejected."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)


class RackRow(LayoutModel):
    """One rack row along an aisle: a number of positions, each with a number of levels."""

    positions: PositiveInt
    levels: PositiveInt

    @property
    def capacity(self) -> int:
        """Pallet positions in the row: positions x levels."""
        return self.positions * self.levels


class Aisle(LayoutModel):
    """One aisle: one or two rack rows facing it."""

    rack_rows: tuple[RackRow, ...] = Field(min_length=1, max_length=2)

    @property
    def capacity(self) -> int:
        """Pallet positions in the aisle: the sum over its rack rows."""
        return sum(row.capacity for row in self.rack_rows)


class Hall(LayoutModel):
    """One hall: its aisles in order, each with its own rack rows."""

    name: str
    aisles: tuple[Aisle, ...] = Field(min_length=1)
    dangerous_goods: bool = False

    @property
    def capacity(self) -> int:
        """Pallet positions in the hall: the sum over its aisles."""
        return sum(aisle.capacity for aisle in self.aisles)
