"""Warehouse layout: halls of pallet racks as validated, immutable configuration."""

from pydantic import BaseModel, ConfigDict, PositiveInt
from pydantic import Field as PydanticField


class RackRow(BaseModel):
    """One rack row along an aisle: a number of positions, each with a number of levels."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)
    positions: PositiveInt
    levels: PositiveInt

    @property
    def capacity(self) -> int:
        """Pallet positions in the row: positions x levels."""
        return self.positions * self.levels


class Aisle(BaseModel):
    """One aisle: one or two rack rows facing it."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)

    rack_rows: tuple[RackRow, ...] = PydanticField(min_length=1, max_length=2)

    @property
    def capacity(self) -> int:
        """Pallet positions in the aisle: the sum over its rack rows."""
        return sum(row.capacity for row in self.rack_rows)


class Hall(BaseModel):
    """One hall: its aisles in order, each with its own rack rows."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)

    name: str
    aisles: tuple[Aisle, ...] = PydanticField(min_length=1)
    dangerous_goods: bool = False

    @property
    def capacity(self) -> int:
        """Pallet positions in the hall: the sum over its aisles."""
        return sum(aisle.capacity for aisle in self.aisles)
