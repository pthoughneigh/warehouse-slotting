"""Tests for the warehouse layout: capacities, limits and immutability."""

import pytest
from pydantic import ValidationError

from slotting.layout import Aisle, Hall, RackRow


def test_rack_row_capacity_equals_levels_times_positions() -> None:
    rack_row = RackRow(levels=8, positions=37)

    assert rack_row.capacity == rack_row.levels * rack_row.positions


def test_aisle_holds_the_sum_of_its_rack_rows() -> None:
    aisle = Aisle(rack_rows=(RackRow(levels=8, positions=37), RackRow(levels=8, positions=34)))

    assert aisle.capacity == sum(rack_row.capacity for rack_row in aisle.rack_rows)


def test_hall_holds_the_sum_of_its_aisles() -> None:
    hall = Hall(
        name="Halle1",
        aisles=(
            Aisle(rack_rows=(RackRow(levels=8, positions=37), RackRow(levels=8, positions=34))),
            Aisle(rack_rows=(RackRow(levels=8, positions=37), RackRow(levels=8, positions=30))),
        ),
    )

    assert hall.capacity == sum(aisle.capacity for aisle in hall.aisles)


def test_aisle_needs_one_or_two_rack_rows() -> None:
    aisle_pass_one = Aisle(rack_rows=(RackRow(levels=8, positions=37),))
    aisle_pass_two = Aisle(
        rack_rows=(RackRow(levels=8, positions=37), RackRow(levels=8, positions=34))
    )
    assert len(aisle_pass_one.rack_rows) == 1
    assert len(aisle_pass_two.rack_rows) == 2

    with pytest.raises(ValidationError) as excinfo:
        Aisle(
            rack_rows=(
                RackRow(levels=8, positions=37),
                RackRow(levels=8, positions=34),
                RackRow(levels=8, positions=30),
            )
        )

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "too_long"
    assert errors[0]["loc"] == ("rack_rows",)
    assert errors[0]["ctx"]["max_length"] == 2
    assert errors[0]["ctx"]["actual_length"] == 3

    with pytest.raises(ValidationError) as excinfo:
        Aisle(rack_rows=())

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "too_short"
    assert errors[0]["loc"] == ("rack_rows",)
    assert errors[0]["ctx"]["min_length"] == 1
    assert errors[0]["ctx"]["actual_length"] == 0


def test_hall_needs_at_least_one_aisle() -> None:
    with pytest.raises(ValidationError) as excinfo:
        Hall(name="Hall1", aisles=())

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "too_short"
    assert errors[0]["loc"] == ("aisles",)
    assert errors[0]["ctx"]["min_length"] == 1
    assert errors[0]["ctx"]["actual_length"] == 0


def test_hall_cannot_be_changed_after_creation() -> None:
    hall = Hall(name="Hall1", aisles=(Aisle(rack_rows=(RackRow(levels=8, positions=37),)),))

    with pytest.raises(ValidationError) as excinfo:
        hall.name = "Hall2"  # type: ignore[misc]

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "frozen_instance"
    assert errors[0]["loc"] == ("name",)

    assert hall.name == "Hall1"
