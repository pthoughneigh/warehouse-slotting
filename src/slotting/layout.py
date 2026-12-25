"""Warehouse layout: halls of pallet racks as validated, immutable configuration."""

from collections import Counter
from itertools import pairwise
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator

# three digits, the first is the hall
RowNumber = Annotated[int, Field(ge=100, le=999)]
# numbered from 1, at most three digits on the label
LabelNumber = Annotated[int, Field(ge=1, le=999)]


class LayoutModel(BaseModel):
    """Base for the layout models: immutable, and unknown fields are rejected."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", frozen=True)


class FloorSection(LayoutModel):
    """A run of positions on level 1: from start on, width positions wide."""

    start: PositiveInt
    width: PositiveInt = 3


class Passage(FloorSection):
    """A passage under a rack row: no pallet place on level 1 at its positions."""


class HandoverZone(FloorSection):
    """A handover zone in a rack row: level 1 at its positions, where pallets change trucks."""


class Location(LayoutModel):
    """One pallet position in the warehouse: its rack row, position and level."""

    row_number: RowNumber
    position: LabelNumber
    level: LabelNumber

    @property
    def label(self) -> str:
        """The location number as printed on the rack label, such as 125-020-003."""
        return f"{self.row_number:03}-{self.position:03}-{self.level:03}"


class RackRow(LayoutModel):
    """One rack row along an aisle: positions and levels numbered from 1, level 1 at the floor."""

    number: RowNumber
    positions: LabelNumber
    levels: LabelNumber
    passages: tuple[Passage, ...] = ()
    handover_zones: tuple[HandoverZone, ...] = ()

    @property
    def locations(self) -> tuple[Location, ...]:
        """Every location of the row that can store a pallet."""
        unavailable_positions = {
            position
            for section in self.floor_sections
            for position in range(section.start, section.start + section.width)
        }

        return tuple(
            Location(row_number=self.number, position=position, level=level)
            for position in range(1, self.positions + 1)
            for level in range(1, self.levels + 1)
            if level > 1 or position not in unavailable_positions
        )

    @property
    def floor_sections(self) -> tuple[FloorSection, ...]:
        """Passages and handover zones together: the parts of level 1 that store no pallets."""
        return self.passages + self.handover_zones

    @property
    def capacity(self) -> int:
        """Pallet positions in the row: positions x levels, minus passages and handover zones."""
        return self.positions * self.levels - sum(section.width for section in self.floor_sections)

    @model_validator(mode="after")
    def check_floor_sections_fit_in_row(self) -> Self:
        """Reject a passage or handover zone that runs past the last position of the row."""

        for section in self.floor_sections:
            if section.start + section.width - 1 > self.positions:
                raise ValueError(
                    f"floor section from position {section.start} with width {section.width} "
                    f"does not fit in {self.positions} positions"
                )

        return self

    @model_validator(mode="after")
    def check_floor_sections_do_not_overlap(self) -> Self:
        """Reject passages and handover zones that share a position."""
        sections_sorted = sorted(self.floor_sections, key=lambda section: section.start)
        for first, second in pairwise(sections_sorted):
            if first.start + first.width - 1 >= second.start:
                raise ValueError(
                    f"floor sections from position {first.start} and {second.start} overlap"
                )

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


class Warehouse(LayoutModel):
    """The whole warehouse: its halls, each with a unique name."""

    halls: tuple[Hall, ...] = Field(min_length=1)

    @property
    def rack_rows(self) -> tuple[RackRow, ...]:
        """All rack rows of the warehouse, hall by hall and aisle by aisle."""
        return tuple(
            rack_row for hall in self.halls for aisle in hall.aisles for rack_row in aisle.rack_rows
        )

    @property
    def locations(self) -> tuple[Location, ...]:
        """Every location of the warehouse that can store a pallet."""
        return tuple(
            location
            for hall in self.halls
            for aisle in hall.aisles
            for rack_row in aisle.rack_rows
            for location in rack_row.locations
        )

    @property
    def capacity(self) -> int:
        """Pallet positions in the warehouse: the sum over its halls."""
        return sum(hall.capacity for hall in self.halls)

    @model_validator(mode="after")
    def check_hall_names_are_unique(self) -> Self:
        """Reject halls that share a name."""
        name_counts = Counter(hall.name for hall in self.halls)
        duplicates = [name for name, count in name_counts.items() if count > 1]
        if duplicates:
            raise ValueError(f"hall names used more than once: {', '.join(duplicates)}")

        return self

    @model_validator(mode="after")
    def check_rack_row_numbers_are_unique(self) -> Self:
        """Reject rack rows that share a number."""
        row_number_counts = Counter(
            rack_row.number
            for hall in self.halls
            for aisle in hall.aisles
            for rack_row in aisle.rack_rows
        )
        duplicates = [
            str(row_number) for row_number, count in row_number_counts.items() if count > 1
        ]
        if duplicates:
            raise ValueError(f"rack row numbers used more than once: {', '.join(duplicates)}")

        return self
