# Part 2: Heatwaves and coldwaves (PySpark)

Detects KNMI heatwaves and coldwaves at De Bilt (station `260_T_a`) from 10-minute readings
between April 2003 and March 2025, and shows them in a small local dashboard.

On the provided data it finds 13 heatwaves and 1 coldwave, and every row matches the lists KNMI
publishes for De Bilt ([heatwaves](https://www.knmi.nl/nederland-nu/klimatologie/lijsten/hittegolven),
[coldwaves](https://www.knmi.nl/nederland-nu/klimatologie/lijsten/koudegolven)). A test checks this.

## Quickstart

Run everything from the repo root. You need [uv](https://docs.astral.sh/uv/) and Java 17 or 21.

1. Download the KNMI Parquet file from the link in the assessment brief and save it as
   `part2-coding/data/knmi.parquet`.
2. Install, run the pipeline, and open the dashboard:

```sh
make sync        # install Python 3.13 dependencies with uv
make pipeline    # print both tables and write data/output/heatwaves.csv and coldwaves.csv
make dashboard   # open http://localhost:8501 (Ctrl+C to stop)
```

### With Docker

No local Python or Java needed, only a Docker daemon. On macOS without Docker Desktop,
[Colima](https://github.com/abiosoft/colima) works:

```sh
brew install colima docker docker-buildx   # once
colima start --cpu 4 --memory 6            # once per boot

make docker-pipeline    # build the image and run the pipeline
make docker-dashboard   # build the image and serve the dashboard at http://localhost:8501
```

Both mount `part2-coding/data` into the container, so the input and output stay on your machine.
Without `make`, from `part2-coding/`:

```sh
docker build -t heatwaves .
docker run --rm -v "$PWD/data:/app/data" heatwaves                          # pipeline
docker run --rm -p 8501:8501 -v "$PWD/data:/app/data" heatwaves dashboard   # dashboard
```

### Options

```sh
make pipeline ARGS="--min-coverage 0.9"                  # stricter coverage rule
make pipeline ARGS="--input other.parquet --output out"  # other paths, relative to part2-coding/
```

| Option | Default | Meaning |
|---|---|---|
| `--input` | `data/knmi.parquet` | KNMI 10-minute Parquet file |
| `--output` | `data/output` | Directory for `heatwaves.csv` and `coldwaves.csv` |
| `--min-coverage` | `0.8` | Share of a day's 144 readings needed to trust its max and min |

## Output

| Heatwaves (`heatwaves.csv`) | Coldwaves (`coldwaves.csv`) |
|---|---|
| `from_date`, `to_date` (inclusive) | `from_date`, `to_date` (inclusive) |
| `duration_days` | `duration_days` |
| `tropical_days` (max ≥ 30.0 °C) | `high_frost_days` (min < −10.0 °C) |
| `max_temp` (°C) | `min_temp` (°C) |

The pipeline also logs, without adding columns, the days it could not use: 12 days with no readings
and 11 days below minimum coverage in the provided file.

## How it works

1. **Validate** (`io.py`): required columns and types, one station, no missing or duplicate
   timestamps. Anything else stops the run with a clear error rather than producing wrong waves.
2. **Daily temperatures** (`daily.py`): each reading is assigned to its KNMI day, and the day's
   max is the highest `TX_DRYB_10` and its min the lowest `TN_DRYB_10`, ignoring nulls.
3. **Waves** (`waves.py`): keep qualifying days, group consecutive dates into runs, and keep the
   runs that meet KNMI's length and extreme-day rules.

### Decisions and why

| Question | Decision | Why |
|---|---|---|
| Which day does a reading belong to? | `DTG` is UTC and marks the **end** of its 10-minute interval, so `00:00` belongs to the previous day | KNMI's convention; a day is 00–24 UTC. The Spark session is pinned to UTC so results do not depend on the machine |
| Daily max and min | Highest `TX_DRYB_10`, lowest `TN_DRYB_10` | These are the 10-minute extremes; `T_DRYB_10` is a single reading and would understate them |
| Incomplete days | A day needs at least 80% of its 144 readings, or its max or min is treated as unknown | Patchy days can understate a max; configurable with `--min-coverage` |
| Gaps | A missing or unknown day breaks a run | A wave must be consecutive days, and an unknown day cannot be shown to qualify |
| Thresholds | ≥ 25.0 and ≥ 30.0 inclusive; < 0.0 and < −10.0 exclusive | KNMI's wording ("25,0 °C of hoger", "lager dan 0,0 °C") |

### Known limits

- The data starts on 1 April 2003, so a coldwave in early 2003 would be missed, and a wave running
  over the start would be cut short. It ends on 1 March 2025, so KNMI's two 2025 heatwaves are out
  of range.
- The input is unvalidated KNMI data. Validation checks its structure, not the plausibility of each
  reading (for example a sensor spike); values in this file range from −18.9 to 37.5 °C.

## Tests

`make check` runs ruff, mypy in strict mode and pytest; CI runs it on every pull request and also
builds the Docker image and checks it can start Spark.

| Test file | Covers |
|---|---|
| `test_daily.py` | Midnight boundary, max and min columns, nulls, coverage threshold |
| `test_waves.py` | Inclusive and exclusive thresholds, 4 versus 5 days, 2 versus 3 extreme days, gaps, ordering |
| `test_io.py` | Each validation rule, CSV output |
| `test_cli.py` | End-to-end run on a small generated Parquet file |
| `test_dashboard.py` | Dashboard renders its metrics, and asks for a pipeline run when there is no output |
| `test_knmi_reference.py` | Results on the real file match a saved copy of KNMI's lists (skipped when the file is absent, as in CI) |
| `test_knmi_site.py` | Parsing KNMI's list pages: Dutch dates, header rows, and failing loudly if the layout changes |
| `integration/test_pipeline_against_knmi.py` | The whole pipeline on the real file, its CSVs compared with KNMI's live website |

### Integration test

```sh
make integration
```

Runs the full pipeline on `data/knmi.parquet`, downloads KNMI's current heatwave and coldwave
lists, and compares every wave that lies within the data's date range. It needs the data file and
internet access, so it is excluded from `make test` and CI. If either is missing it is skipped
with a warning that says why. HTTPS is verified against `certifi`'s certificate bundle, so it
works even where Python has no system certificates set up (such as the python.org macOS installer).

## Running it at scale on Databricks

The code is plain PySpark, so the logic carries over unchanged. What would change:

- **Storage:** read the readings from a bronze Delta table in Unity Catalog instead of a Parquet
  file, and write the wave tables as Delta tables (`saveAsTable`) instead of CSV.
- **Many stations:** partition the window by station (`Window.partitionBy("station")`, noted in
  `waves.py`) and drop the one-station check, so each station's days are processed in parallel.
- **Schedule and increments:** run as a Databricks job from a wheel, deployed with Databricks Asset
  Bundles. Each run would recompute only recent months plus a few days of overlap, since a wave can
  span a month boundary, and MERGE the results.
- **Data quality:** the validation rules become expectations on the silver table, with failing rows
  quarantined rather than failing the whole run.
- **Reporting:** the Streamlit dashboard is for local review only. In production, Power BI (on
  Microsoft Fabric or through a Databricks SQL connection) would read the Delta tables.

## Next steps

- Add a plausibility check on readings (spikes between consecutive 10-minute values).
- Report runs that end next to a gap, since a missing day may have split a real wave.
- Run the Docker image in CI against a small sample file, so the full pipeline runs there too.

## Layout

| Path | Contents |
|---|---|
| `src/heatwaves/io.py` | Read, validate and write |
| `src/heatwaves/daily.py` | Daily max and min with coverage |
| `src/heatwaves/waves.py` | Heatwave and coldwave detection |
| `src/heatwaves/cli.py` | `heatwaves` command |
| `src/heatwaves/dashboard.py` | Streamlit dashboard |
| `tests/` | Tests, one file per module |
| `Dockerfile`, `docker-entrypoint.sh` | Container for the pipeline and the dashboard |
| `data/` | Input and output, not in git |
