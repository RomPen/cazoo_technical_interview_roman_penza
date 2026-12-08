# Part 2: Heatwaves and coldwaves (PySpark)

Detect KNMI heatwaves and coldwaves at De Bilt (station `260_T_a`) from 2003 onwards, using
10-minute readings in a single Parquet file.

> Work in progress. The quickstart below covers local development only. The Docker setup is
> still to do (see checklist).

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and Java 17 or 21 (for Spark). Run from the repo root.

```sh
make sync
# download the KNMI Parquet file from the link in the assessment into part2-coding/data/
make check
```

## Common commands

Run `make` targets from the repo root, and `uv` commands from `part2-coding/`.

```sh
make sync        # install dependencies
make test        # run tests
make lint        # check linting and formatting
make format      # apply lint fixes and formatting
make typecheck   # type check with mypy
make check       # lint, type check and test
uv add <package> # add a dependency
```

## Layout

- `src/heatwaves/`: solution code
- `tests/`: tests
- `notebooks/`: exploration
- `data/`: local input and output data (not tracked by git)

## Definitions (from the brief)

| | Heatwave | Coldwave |
|---|---|---|
| Run | ≥ 5 consecutive days with daily max ≥ 25.0 °C | ≥ 5 consecutive days with daily max < 0.0 °C |
| Within the run | ≥ 3 tropical days (daily max ≥ 30.0 °C) | ≥ 3 high frost days (daily min < -10.0 °C) |
| Output | from, to (inclusive), duration, tropical days, max temp | from, to (inclusive), duration, high frost days, min temp |

Both outputs are required, and nothing beyond them. Exclude empty values from calculations.

## Deliverables checklist

- [ ] PySpark application
- [ ] Quickstart in this README that someone else can follow
- [ ] Docker-ised setup (`Dockerfile`, run instructions)
- [x] CI pipeline (`.github/workflows/ci.yml`: lint, type check, tests)
- [ ] `AI_USAGE.md` at the repo root kept up to date
- [ ] Notes on running a scaled-up version on Databricks
