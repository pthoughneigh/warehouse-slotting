from importlib.metadata import version


def test_import_slotting_passes() -> None:
    """The package installs and imports: the smallest check that the test setup works."""

    import slotting

    assert version("slotting")
    assert slotting.__name__ == "slotting"
