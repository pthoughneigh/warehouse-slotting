"""Tests for the warehouse layout: capacities, limits and immutability."""

import pytest
from pydantic import ValidationError

from slotting.layout import Aisle, Hall, RackRow

FULL_ROW = RackRow(levels=8, positions=37)
LONG_ROW = RackRow(levels=8, positions=34)
SHORT_ROW = RackRow(levels=8, positions=30)


def test_rack_row_capacity_equals_levels_times_positions() -> None:
    """A rack row holds positions x levels pallets."""
    rack_row = FULL_ROW

    assert rack_row.capacity == 296


def test_aisle_holds_the_sum_of_its_rack_rows() -> None:
    """An aisle holds the sum of its rack rows."""
    aisle = Aisle(rack_rows=(FULL_ROW, LONG_ROW))

    assert aisle.capacity == 568


def test_hall_holds_the_sum_of_its_aisles() -> None:
    """A hall holds the sum of its aisles."""
    hall = Hall(
        name="Halle1",
        aisles=(
            Aisle(rack_rows=(FULL_ROW, LONG_ROW)),
            Aisle(rack_rows=(FULL_ROW, SHORT_ROW)),
        ),
    )

    assert hall.capacity == 1104


@pytest.mark.parametrize(
    ("rack_rows", "expected_type"),
    [
        ((), "too_short"),
        ((FULL_ROW, LONG_ROW, SHORT_ROW), "too_long"),
    ],
)
def test_aisle_needs_one_or_two_rack_rows(
    rack_rows: tuple[RackRow, ...],
    expected_type: str,
) -> None:
    """An aisle needs one or two rack rows."""

    with pytest.raises(ValidationError) as excinfo:
        Aisle(rack_rows=rack_rows)

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == expected_type
    assert errors[0]["loc"] == ("rack_rows",)


def test_hall_needs_at_least_one_aisle() -> None:
    """A hall needs at least one aisle."""
    with pytest.raises(ValidationError) as excinfo:
        Hall(name="Hall1", aisles=())

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "too_short"
    assert errors[0]["loc"] == ("aisles",)
    assert errors[0]["ctx"]["min_length"] == 1
    assert errors[0]["ctx"]["actual_length"] == 0


def test_hall_cannot_be_changed_after_creation() -> None:
    """A hall cannot be changed after creation."""
    hall = Hall(name="Hall1", aisles=(Aisle(rack_rows=(FULL_ROW,)),))

    with pytest.raises(ValidationError) as excinfo:
        hall.name = "Hall2"  # type: ignore[misc]

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "frozen_instance"
    assert errors[0]["loc"] == ("name",)

    assert hall.name == "Hall1"


@pytest.mark.parametrize(
    ("name", "expected_type"),
    [
        ("", "string_too_short"),
        ("   ", "string_too_short"),
    ],
)
def test_hall_needs_a_name_that_is_not_empty_or_only_spaces(
    name: str,
    expected_type: str,
) -> None:
    """A hall needs a name that is not empty or only spaces."""

    with pytest.raises(ValidationError) as excinfo:
        Hall(name=name, aisles=(Aisle(rack_rows=(FULL_ROW,)),))

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["ctx"]["min_length"] == 1
    assert errors[0]["type"] == expected_type
    assert errors[0]["loc"] == ("name",)
