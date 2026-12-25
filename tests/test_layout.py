"""Tests for the warehouse layout: capacities, limits and immutability."""

import pytest
from pydantic import ValidationError

from slotting.layout import (
    Aisle,
    Hall,
    HandoverZone,
    Location,
    Passage,
    RackRow,
    Warehouse,
)

FULL_ROW = RackRow(levels=8, positions=37, number=105)
LONG_ROW = RackRow(levels=8, positions=34, number=115)
SHORT_ROW = RackRow(levels=8, positions=30, number=125)

WAREHOUSE = Warehouse(
    halls=(
        Hall(
            name="A",
            aisles=(
                Aisle(rack_rows=(FULL_ROW,)),
                Aisle(rack_rows=(SHORT_ROW,)),
            ),
        ),
        Hall(
            name="B",
            aisles=(Aisle(rack_rows=(RackRow(number=205, positions=37, levels=8),)),),
        ),
    ),
)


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
    "name",
    ["", "   "],
)
def test_hall_needs_a_name_that_is_not_empty_or_only_spaces(
    name: str,
) -> None:
    """A hall needs a name that is not empty or only spaces."""

    with pytest.raises(ValidationError) as excinfo:
        Hall(name=name, aisles=(Aisle(rack_rows=(FULL_ROW,)),))

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["ctx"]["min_length"] == 1
    assert errors[0]["type"] == "string_too_short"
    assert errors[0]["loc"] == ("name",)


@pytest.mark.parametrize(
    ("passages", "expected_capacity"),
    [
        ((), 296),
        ((Passage(start=10),), 293),
        (
            (
                Passage(start=10),
                Passage(start=20, width=4),
            ),
            289,
        ),
    ],
)
def test_passages_reduce_rack_row_capacity(
    passages: tuple[Passage, ...], expected_capacity: int
) -> None:
    """Each passage takes its width in positions away from level 1."""

    rack_row = RackRow(positions=37, levels=8, number=105, passages=passages)
    assert rack_row.capacity == expected_capacity


def test_passage_may_end_exactly_at_the_last_position() -> None:
    """A passage may end exactly at the last position."""
    rack_row = RackRow(positions=37, levels=8, number=105, passages=(Passage(start=35, width=3),))
    assert rack_row.capacity == 293


@pytest.mark.parametrize(
    ("passage_start", "passage_width"),
    [(36, 3), (1, 38), (38, 1)],
)
def test_passage_that_runs_past_the_last_position_is_rejected(
    passage_start: int, passage_width: int
) -> None:
    """A passage that runs past the last position is rejected."""

    with pytest.raises(ValidationError) as excinfo:
        RackRow(
            positions=37,
            levels=8,
            number=105,
            passages=(Passage(start=passage_start, width=passage_width),),
        )

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "value_error"
    assert errors[0]["loc"] == ()
    assert "does not fit" in errors[0]["msg"]


def test_adjacent_passages_are_allowed() -> None:
    """Passages may stand side by side."""
    rack_row = RackRow(
        positions=37,
        levels=8,
        number=105,
        passages=(
            Passage(start=10, width=3),
            Passage(start=13, width=3),
        ),
    )
    assert rack_row.capacity == 290


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (Passage(start=10, width=3), Passage(start=12, width=3)),
        (Passage(start=10, width=3), Passage(start=10, width=3)),
        (Passage(start=10, width=5), Passage(start=11, width=2)),
        (Passage(start=12, width=3), Passage(start=10, width=3)),
    ],
)
def test_overlapping_passages_are_rejected(first: Passage, second: Passage) -> None:
    """Passages that share a position are rejected."""
    with pytest.raises(ValidationError) as excinfo:
        RackRow(positions=37, levels=8, number=105, passages=(first, second))

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "value_error"
    assert errors[0]["loc"] == ()
    assert "overlap" in errors[0]["msg"]


@pytest.mark.parametrize(
    ("handover_zones", "expected_capacity"),
    [
        ((), 296),
        ((HandoverZone(start=1),), 293),
        (
            (
                HandoverZone(start=1),
                HandoverZone(start=20, width=2),
            ),
            291,
        ),
    ],
)
def test_each_handover_zone_reduces_level_one_positions_by_its_width(
    handover_zones: tuple[HandoverZone, ...], expected_capacity: int
) -> None:
    """Each handover zone takes its width in positions away from level 1."""
    rack_row = RackRow(positions=37, levels=8, number=105, handover_zones=handover_zones)
    assert rack_row.capacity == expected_capacity


def test_handover_zone_that_runs_past_the_last_position_is_rejected() -> None:
    """A handover zone that runs past the last position is rejected."""
    with pytest.raises(ValidationError) as excinfo:
        RackRow(
            positions=37, levels=8, number=105, handover_zones=(HandoverZone(start=36, width=3),)
        )

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "value_error"
    assert errors[0]["loc"] == ()
    assert "does not fit" in errors[0]["msg"]


def test_handover_zone_and_a_passage_share_a_position_rejected() -> None:
    """A handover zone and a passage that share a position are rejected."""
    with pytest.raises(ValidationError) as excinfo:
        RackRow(
            positions=37,
            levels=8,
            number=105,
            handover_zones=(HandoverZone(start=1, width=3),),
            passages=(Passage(start=3, width=3),),
        )

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "value_error"
    assert errors[0]["loc"] == ()
    assert "overlap" in errors[0]["msg"]


def test_handover_zone_and_a_passage_may_stand_side_by_side() -> None:
    """A handover zone and a passage may stand side by side."""
    rack_row = RackRow(
        positions=37,
        levels=8,
        number=105,
        handover_zones=(HandoverZone(start=1, width=3),),
        passages=(Passage(start=4, width=3),),
    )

    assert rack_row.capacity == 290


def test_warehouse_holds_the_sum_of_its_halls() -> None:
    """A warehouse holds the sum of its halls."""
    warehouse = WAREHOUSE

    assert warehouse.capacity == 832


def test_warehouse_needs_at_least_one_hall() -> None:
    """A warehouse needs at least one hall."""
    with pytest.raises(ValidationError) as excinfo:
        Warehouse(halls=())

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "too_short"
    assert errors[0]["loc"] == ("halls",)
    assert "at least 1 item" in errors[0]["msg"]


def test_two_halls_with_the_same_name_rejected() -> None:
    """Two halls with the same name are rejected."""
    with pytest.raises(ValidationError) as excinfo:
        Warehouse(
            halls=(
                Hall(
                    name="Hall 1",
                    aisles=(
                        Aisle(
                            rack_rows=(FULL_ROW,),
                        ),
                    ),
                ),
                Hall(
                    name="Hall 1",
                    aisles=(
                        Aisle(
                            rack_rows=(SHORT_ROW,),
                        ),
                    ),
                ),
            )
        )
    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == "value_error"
    assert errors[0]["loc"] == ()
    assert "hall names used more than once: Hall 1" in errors[0]["msg"]


@pytest.mark.parametrize(
    ("number", "expected_type"),
    [
        (99, "greater_than_equal"),
        (1000, "less_than_equal"),
    ],
)
def test_rack_row_number_needs_three_digits(number: int, expected_type: str) -> None:
    """A rack row number needs three digits."""
    with pytest.raises(ValidationError) as excinfo:
        RackRow(positions=37, levels=8, number=number)

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["type"] == expected_type
    assert errors[0]["loc"] == ("number",)


@pytest.mark.parametrize(
    ("halls",),
    [
        (
            (
                Hall(
                    name="Hall1",
                    aisles=(
                        Aisle(rack_rows=(FULL_ROW,)),
                        Aisle(rack_rows=(FULL_ROW,)),
                    ),
                ),
            ),
        ),
        (
            (
                Hall(name="Hall1", aisles=(Aisle(rack_rows=(FULL_ROW,)),)),
                Hall(
                    name="Hall2",
                    aisles=(Aisle(rack_rows=(FULL_ROW,)),),
                ),
            ),
        ),
    ],
)
def test_rack_rows_with_the_same_number_are_rejected(halls: tuple[Hall, ...]) -> None:
    """Two rack rows with the same number are rejected, in one hall or in two."""
    with pytest.raises(ValidationError) as excinfo:
        Warehouse(halls=halls)

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == ()
    assert errors[0]["type"] == "value_error"
    assert "rack row numbers used more than once: 105" in errors[0]["msg"]


@pytest.mark.parametrize(
    ("row_number", "position", "level", "expected_label"),
    [(125, 20, 3, "125-020-003"), (205, 100, 12, "205-100-012")],
)
def test_location_label_has_three_digits_per_part(
    row_number: int, position: int, level: int, expected_label: str
) -> None:
    """Each part of a location label has three digits, with leading zeros."""
    location = Location(row_number=row_number, position=position, level=level)

    assert location.label == expected_label


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("row_number", 99),
        ("row_number", 1000),
        ("position", 0),
        ("position", 1000),
        ("level", 0),
        ("level", 1000),
    ],
)
def test_location_that_does_not_fit_the_label_is_rejected(
    field: str,
    value: int,
) -> None:
    """A row number, position or level that does not fit the label is rejected."""

    values = {"row_number": 125, "position": 20, "level": 3}
    values[field] = value

    with pytest.raises(ValidationError) as excinfo:
        Location(**values)

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == (field,)


def test_rack_row_lists_its_locations_without_level_one_under_a_passage() -> None:
    """A rack row lists its locations, without level 1 under a passage."""

    rack_row = RackRow(number=105, positions=3, levels=2, passages=(Passage(start=2, width=1),))
    assert [location.label for location in rack_row.locations] == [
        "105-001-001",
        "105-001-002",
        "105-002-002",
        "105-003-001",
        "105-003-002",
    ]


@pytest.mark.parametrize(
    ("passages", "handover_zones"),
    [
        ((), ()),
        (
            (Passage(start=10),),
            (),
        ),
        (
            (Passage(start=35),),
            (HandoverZone(start=1),),
        ),
    ],
)
def test_rack_row_has_as_many_locations_as_its_capacity(
    passages: tuple[Passage, ...], handover_zones: tuple[HandoverZone, ...]
) -> None:
    """A rack row has exactly as many locations as its capacity."""
    rack_row = RackRow(
        number=105, positions=37, levels=8, passages=passages, handover_zones=handover_zones
    )
    assert len(rack_row.locations) == rack_row.capacity


@pytest.mark.parametrize(
    ("positions", "levels", "expected_loc"),
    [(0, 8, "positions"), (1000, 8, "positions"), (37, 0, "levels"), (37, 1000, "levels")],
)
def test_rack_row_needs_one_to_999_positions_and_levels(
    positions: int, levels: int, expected_loc: str
) -> None:
    """A rack row needs 1 to 999 positions and levels."""
    with pytest.raises(ValidationError) as excinfo:
        RackRow(number=105, positions=positions, levels=levels)

    errors = excinfo.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == (expected_loc,)


def test_every_location_in_a_warehouse_has_its_own_label() -> None:
    """Every location in a warehouse has its own label."""
    warehouse = WAREHOUSE

    labels = [location.label for location in warehouse.locations]

    assert len(labels) == 832
    assert len(set(labels)) == 832
