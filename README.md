# warehouse-slotting

Recommends where each pallet should be stored and when to replenish, to cut forklift travel and picker waiting time in a multi-hall pallet warehouse.

**Status:** early work in progress. The layout model is built and tested: halls, aisles and rack rows as validated configuration, and every storage location with its label. The simulation, forecasts and assistant described below are not built yet.

## The problem

In many pallet warehouses a new pallet gets the first free location. Weeks later, when a picking location runs low, the replenishment pallet may stand in another hall, and the picker waits while it travels. A full pallet for shipping costs one move. A replenishment costs several moves, a return trip for the leftover, and someone's waiting time.

## What it will do

- Simulate a configurable multi-hall pallet warehouse: receiving, storage, replenishment, picking, a lift to an upper picking area, and shipping.
- Compare storage and replenishment rules on the same simulated days, with paired confidence intervals.
- Forecast article turnover and how long each pallet will stay, and use both for storage and for replenishing before a picking location runs empty.
- Explain every recommendation through an assistant whose numbers come from code, not from the language model.

## Data

Public datasets and simulated data only. See [ADR 0001](decisions/0001-public-and-simulated-data-only.md).

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pre-commit install
uv run pytest
```

The same checks run in CI on every push: `ruff format --check`, `ruff check`, `mypy`, and `pytest` with coverage.
